"""Emission calculation and activity logging routes (/api/emissions/*)."""

from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request

from middleware.auth import require_auth
from services.calculator import (
    ValidationError,
    calculate_emission,
    calculate_total_emissions,
)
from services import carbon_interface
from services.database import db
from services.emission_factors import get_all_factors
from services.sync_service import sync_user_derived_records

emissions_bp = Blueprint("emissions", __name__, url_prefix="/api/emissions")


def _save_category_entry(category, data):
    """Shared helper to validate, calculate, and persist an emission entry."""
    note = str(data.get("note", "")).strip()[:240]

    # Default electricity region from the user's profile when omitted
    if category == "electricity" and not data.get("region"):
        data = {**data, "region": g.current_user.get("electricity_region", "IN")}

    try:
        activity_date = _validate_iso_date(data.get("date"))
        calculated = calculate_emission(category, data)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    record = db.create_emission({
        **calculated,
        "user_id": g.user_id,
        "date": activity_date,
        "user_note": note,
    })

    # Persist updated monthly summary, carbon budget snapshot, and achievements
    sync_user_derived_records(g.user_id, g.current_user, month_key=activity_date[:7])
    return jsonify({"entry": record}), 201


def _validate_iso_date(date_str):
    """Validate YYYY-MM-DD date string; default to today (UTC) if empty."""
    if not date_str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
    raw = str(date_str).strip()[:10]
    try:
        datetime.strptime(raw, "%Y-%m-%d")
        return raw
    except ValueError as exc:
        raise ValidationError("Date must be in YYYY-MM-DD format.") from exc


@emissions_bp.route("/factors", methods=["GET"])
def list_factors():
    """Public endpoint returning documented emission factors and Carbon Interface capabilities."""
    return jsonify({
        "factors": get_all_factors(),
        "carbon_interface": carbon_interface.get_supported_capabilities(),
    }), 200


@emissions_bp.route("/carbon-interface/vehicle-makes", methods=["GET"])
@require_auth
def get_ci_vehicle_makes():
    """Return Carbon Interface vehicle makes for supported car model lookups."""
    makes, err = carbon_interface.list_vehicle_makes()
    if err:
        return jsonify({"error": err, "makes": []}), 502
    return jsonify({"makes": makes}), 200


@emissions_bp.route("/carbon-interface/vehicle-models/<make_id>", methods=["GET"])
@require_auth
def get_ci_vehicle_models(make_id):
    """Return Carbon Interface vehicle models for a given make ID."""
    models, err = carbon_interface.list_vehicle_models(make_id)
    if err:
        return jsonify({"error": err, "models": []}), 502
    return jsonify({"models": models}), 200


@emissions_bp.route("/calculate", methods=["POST"])
@require_auth
def preview_calculation():
    """Calculate emissions without saving to the database (for live previews)."""
    data = request.get_json(silent=True) or {}
    category = data.get("category")
    try:
        result = calculate_emission(category, data)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"calculation": result}), 200


@emissions_bp.route("", methods=["GET"])
@require_auth
def list_emissions():
    """List the authenticated user's emission entries with optional filters."""
    category = request.args.get("category", "").strip().lower() or None
    if category and category not in {"transport", "food", "electricity"}:
        return jsonify({"error": "Invalid category filter."}), 400

    start_date = request.args.get("start_date", "").strip() or None
    end_date = request.args.get("end_date", "").strip() or None
    try:
        if start_date:
            start_date = _validate_iso_date(start_date)
        if end_date:
            end_date = _validate_iso_date(end_date)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    entries = db.list_emissions(
        g.user_id, category=category, start_date=start_date, end_date=end_date
    )
    total_kg = round(sum(float(e.get("emissions_kg", 0)) for e in entries), 3)
    return jsonify({"entries": entries, "count": len(entries), "total_kg": total_kg}), 200


@emissions_bp.route("", methods=["POST"])
@require_auth
def create_emission():
    """Validate, calculate, and store a new emission entry for any category."""
    data = request.get_json(silent=True) or {}
    category = str(data.get("category", "")).strip().lower()
    if category not in {"transport", "food", "electricity"}:
        return jsonify({
            "error": "Category must be one of: 'transport', 'food', or 'electricity'."
        }), 400
    return _save_category_entry(category, data)


@emissions_bp.route("/transport", methods=["POST"])
@require_auth
def create_transport_emission():
    """Dedicated endpoint for adding a transportation activity."""
    data = request.get_json(silent=True) or {}
    return _save_category_entry("transport", data)


@emissions_bp.route("/food", methods=["POST"])
@require_auth
def create_food_emission():
    """Dedicated endpoint for adding a food consumption activity (g, kg, or servings)."""
    data = request.get_json(silent=True) or {}
    return _save_category_entry("food", data)


@emissions_bp.route("/electricity", methods=["POST"])
@require_auth
def create_electricity_emission():
    """Dedicated endpoint for adding household electricity consumption (kWh)."""
    data = request.get_json(silent=True) or {}
    return _save_category_entry("electricity", data)


@emissions_bp.route("/totals", methods=["GET"])
@require_auth
def get_emission_totals():
    """Retrieve total emissions by adding transport, food, and electricity."""
    entries = db.list_emissions(g.user_id)
    month_prefix = datetime.now(timezone.utc).strftime("%Y-%m")

    def _sum_categories(items):
        transport = sum(float(e.get("emissions_kg", 0)) for e in items if e.get("category") == "transport")
        food = sum(float(e.get("emissions_kg", 0)) for e in items if e.get("category") == "food")
        electricity = sum(float(e.get("emissions_kg", 0)) for e in items if e.get("category") == "electricity")
        return calculate_total_emissions(transport, food, electricity)

    month_entries = [e for e in entries if str(e.get("date", "")).startswith(month_prefix)]
    all_time = _sum_categories(entries)
    monthly = _sum_categories(month_entries)

    return jsonify({
        **all_time,
        "monthly": monthly,
        "all_time": all_time,
        "entry_count": len(entries),
    }), 200


@emissions_bp.route("/summaries", methods=["GET"])
@require_auth
def list_monthly_summaries():
    """Retrieve stored monthly carbon emission calculation summaries."""
    summaries = db.list_monthly_summaries(g.user_id, limit=12)
    return jsonify({"summaries": summaries, "count": len(summaries)}), 200


@emissions_bp.route("/<entry_id>", methods=["DELETE"])
@require_auth
def delete_emission(entry_id):
    """Delete an emission entry owned by the authenticated user."""
    existing = db.get_emission(g.user_id, entry_id)
    if not existing:
        return jsonify({"error": "Activity entry not found."}), 404
    deleted = db.delete_emission(g.user_id, entry_id)
    if not deleted:
        return jsonify({"error": "Activity entry not found."}), 404
    deleted_month = str(existing.get("date", ""))[:7] or None
    sync_user_derived_records(g.user_id, g.current_user, month_key=deleted_month)
    return jsonify({"deleted": True, "id": entry_id}), 200
