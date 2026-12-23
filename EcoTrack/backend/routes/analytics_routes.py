"""Analytics, budget tracking, emission history, and badge routes (/api/analytics/*)."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from flask import Blueprint, g, jsonify, request

from config import Config
from middleware.auth import require_auth
from services.badges import evaluate_badges
from services.database import db
from services.sync_service import compute_budget_snapshot

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _parse_date(date_str):
    try:
        return datetime.strptime(str(date_str)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


@analytics_bp.route("/summary", methods=["GET"])
@require_auth
def get_summary():
    """Return dashboard KPIs, carbon budget progress, category breakdown, and recent logs."""
    entries = db.list_emissions(g.user_id)
    now = datetime.now(timezone.utc).date()
    month_prefix = now.strftime("%Y-%m")
    week_start = now - timedelta(days=6)

    month_entries = [e for e in entries if str(e.get("date", "")).startswith(month_prefix)]
    week_entries = [
        e for e in entries
        if (_parse_date(e.get("date")) is not None and week_start <= _parse_date(e.get("date")) <= now)
    ]

    monthly_total = sum(float(e.get("emissions_kg", 0)) for e in month_entries)
    weekly_total = sum(float(e.get("emissions_kg", 0)) for e in week_entries)
    all_time_total = sum(float(e.get("emissions_kg", 0)) for e in entries)

    by_category = {"transport": 0.0, "food": 0.0, "electricity": 0.0}
    for e in month_entries:
        cat = e.get("category")
        if cat in by_category:
            by_category[cat] += float(e.get("emissions_kg", 0))

    monthly_budget = float(g.current_user.get("monthly_budget_kg", Config.DEFAULT_MONTHLY_BUDGET_KG))
    budget_snapshot = compute_budget_snapshot(entries, g.current_user)
    badge_summary = evaluate_badges(entries, monthly_budget)

    return jsonify({
        "monthly_total_kg": round(monthly_total, 2),
        "weekly_total_kg": round(weekly_total, 2),
        "all_time_total_kg": round(all_time_total, 2),
        "daily_avg_month_kg": round(monthly_total / max(now.day, 1), 2),
        "total_entries": len(entries),
        "monthly_entries": len(month_entries),
        "by_category": {k: round(v, 2) for k, v in by_category.items()},
        "budget": budget_snapshot,
        "badges_earned": badge_summary["earned_count"],
        "badges_total": badge_summary["total_count"],
        "max_streak_days": badge_summary["max_streak_days"],
        "recent_entries": entries[:5],
    }), 200


@analytics_bp.route("/history", methods=["GET"])
@require_auth
def get_history():
    """Return time-series data for weekly (last 7 days) or monthly (last 6 months) charts."""
    period = request.args.get("period", "weekly").strip().lower()
    if period not in {"weekly", "monthly"}:
        return jsonify({"error": "period must be 'weekly' or 'monthly'."}), 400

    entries = db.list_emissions(g.user_id)
    now = datetime.now(timezone.utc).date()

    if period == "weekly":
        days = [now - timedelta(days=offset) for offset in range(6, -1, -1)]
        buckets = {
            d.strftime("%Y-%m-%d"): {
                "label": d.strftime("%a %d"),
                "date": d.strftime("%Y-%m-%d"),
                "transport": 0.0,
                "food": 0.0,
                "electricity": 0.0,
                "total": 0.0,
            }
            for d in days
        }
        for e in entries:
            key = str(e.get("date", ""))[:10]
            if key in buckets:
                cat = e.get("category")
                kg = float(e.get("emissions_kg", 0))
                if cat in {"transport", "food", "electricity"}:
                    buckets[key][cat] += kg
                buckets[key]["total"] += kg

        series = [
            {
                **row,
                "transport": round(row["transport"], 2),
                "food": round(row["food"], 2),
                "electricity": round(row["electricity"], 2),
                "total": round(row["total"], 2),
            }
            for row in buckets.values()
        ]
        return jsonify({"period": "weekly", "series": series}), 200

    # Monthly: last 6 calendar months
    months = []
    year, month = now.year, now.month
    for _ in range(6):
        months.append((year, month))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    months.reverse()

    buckets = {}
    for y, m in months:
        key = f"{y:04d}-{m:02d}"
        label = datetime(y, m, 1).strftime("%b %Y")
        buckets[key] = {
            "label": label,
            "month": key,
            "transport": 0.0,
            "food": 0.0,
            "electricity": 0.0,
            "total": 0.0,
        }

    cat_totals = defaultdict(float)
    for e in entries:
        key = str(e.get("date", ""))[:7]
        if key in buckets:
            cat = e.get("category")
            kg = float(e.get("emissions_kg", 0))
            if cat in {"transport", "food", "electricity"}:
                buckets[key][cat] += kg
                cat_totals[cat] += kg
            buckets[key]["total"] += kg

    series = [
        {
            **row,
            "transport": round(row["transport"], 2),
            "food": round(row["food"], 2),
            "electricity": round(row["electricity"], 2),
            "total": round(row["total"], 2),
        }
        for row in buckets.values()
    ]
    return jsonify({
        "period": "monthly",
        "series": series,
        "category_totals": {k: round(v, 2) for k, v in cat_totals.items()},
    }), 200


@analytics_bp.route("/badges", methods=["GET"])
@require_auth
def get_badges():
    """Return and persist achievement badge progress computed from user activity."""
    entries = db.list_emissions(g.user_id)
    monthly_budget = float(g.current_user.get("monthly_budget_kg", Config.DEFAULT_MONTHLY_BUDGET_KG))
    evaluated = evaluate_badges(entries, monthly_budget)
    evaluated["badges"] = db.save_achievements(g.user_id, evaluated["badges"])
    return jsonify(evaluated), 200
