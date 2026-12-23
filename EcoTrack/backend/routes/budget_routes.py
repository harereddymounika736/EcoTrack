"""Carbon budget management routes (/api/budget) supporting daily and monthly goals."""

from flask import Blueprint, g, jsonify, request

from middleware.auth import require_auth
from services.database import db
from services.sync_service import compute_budget_snapshot, sync_user_derived_records

budget_bp = Blueprint("budget", __name__, url_prefix="/api/budget")


def _validate_budget_number(raw, label, max_value):
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a valid number.") from exc
    if val != val or val in (float("inf"), float("-inf")):
        raise ValueError(f"{label} must be a finite number.")
    if val <= 0 or val > max_value:
        raise ValueError(f"{label} must be greater than 0 and up to {max_value:,} kg CO2e.")
    return round(val, 2)


@budget_bp.route("", methods=["GET"])
@require_auth
def get_budget():
    """Retrieve the authenticated user's daily/monthly carbon budget and progress."""
    entries = db.list_emissions(g.user_id)
    snapshot = compute_budget_snapshot(entries, g.current_user)
    db.save_budget(g.user_id, snapshot)
    return jsonify({"budget": snapshot}), 200


@budget_bp.route("", methods=["PUT"])
@require_auth
def update_budget():
    """Update the authenticated user's budget period ('daily' or 'monthly') and limits."""
    data = request.get_json(silent=True) or {}
    updates = {}

    if "budget_period" in data:
        period = str(data["budget_period"]).strip().lower()
        if period not in {"daily", "monthly"}:
            return jsonify({"error": "budget_period must be 'daily' or 'monthly'."}), 400
        updates["budget_period"] = period

    try:
        if "monthly_budget_kg" in data:
            updates["monthly_budget_kg"] = _validate_budget_number(
                data["monthly_budget_kg"], "Monthly carbon budget", 50_000
            )
        if "daily_budget_kg" in data:
            updates["daily_budget_kg"] = _validate_budget_number(
                data["daily_budget_kg"], "Daily carbon budget", 5_000
            )
        if "limit_kg" in data and "monthly_budget_kg" not in data and "daily_budget_kg" not in data:
            target_period = updates.get("budget_period", g.current_user.get("budget_period", "monthly"))
            if target_period == "daily":
                updates["daily_budget_kg"] = _validate_budget_number(
                    data["limit_kg"], "Daily carbon budget", 5_000
                )
            else:
                updates["monthly_budget_kg"] = _validate_budget_number(
                    data["limit_kg"], "Monthly carbon budget", 50_000
                )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if not updates:
        return jsonify({"error": "Provide budget_period, daily_budget_kg, monthly_budget_kg, or limit_kg."}), 400

    updated_user = db.update_user(g.user_id, updates) or g.current_user
    synced = sync_user_derived_records(g.user_id, updated_user)
    return jsonify({"budget": synced["budget"]}), 200
