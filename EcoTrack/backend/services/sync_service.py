"""Keeps derived Firestore records (summaries, budget, achievements) in sync.

Whenever a user adds/deletes an activity or updates their carbon budget,
EcoTrack recalculates the official totals in Python and persists them into:
  - users/{uid}/summaries/{YYYY-MM}
  - users/{uid}/budget/current
  - users/{uid}/achievements/{badgeId}
"""

from datetime import datetime, timezone

from config import Config
from services.badges import evaluate_badges
from services.calculator import calculate_total_emissions
from services.database import db


def _budget_status_label(percent_used):
    if percent_used > 100:
        return "exceeded"
    if percent_used >= 80:
        return "warning"
    return "on_track"


def compute_budget_snapshot(entries, user_record, reference_date=None):
    """Calculate both daily and monthly carbon budget status for a user."""
    user = user_record or {}
    today = reference_date or datetime.now(timezone.utc).date()
    today_str = today.strftime("%Y-%m-%d")
    month_prefix = today.strftime("%Y-%m")

    period = str(user.get("budget_period", "monthly")).strip().lower()
    if period not in {"daily", "monthly"}:
        period = "monthly"

    monthly_limit = round(float(user.get("monthly_budget_kg", Config.DEFAULT_MONTHLY_BUDGET_KG)), 2)
    raw_daily = user.get("daily_budget_kg")
    daily_limit = round(float(raw_daily), 2) if raw_daily is not None else round(monthly_limit / 30.0, 2)

    month_entries = [e for e in entries if str(e.get("date", "")).startswith(month_prefix)]
    day_entries = [e for e in entries if str(e.get("date", ""))[:10] == today_str]

    def _totals(items):
        return calculate_total_emissions(
            transport_kg=sum(float(e.get("emissions_kg", 0) or 0) for e in items if e.get("category") == "transport"),
            food_kg=sum(float(e.get("emissions_kg", 0) or 0) for e in items if e.get("category") == "food"),
            electricity_kg=sum(float(e.get("emissions_kg", 0) or 0) for e in items if e.get("category") == "electricity"),
        )

    month_totals = _totals(month_entries)
    day_totals = _totals(day_entries)

    month_used = round(month_totals["total_kg"], 2)
    month_rem = round(monthly_limit - month_used, 2)
    month_pct = round((month_used / monthly_limit) * 100, 1) if monthly_limit > 0 else 0.0

    day_used = round(day_totals["total_kg"], 2)
    day_rem = round(daily_limit - day_used, 2)
    day_pct = round((day_used / daily_limit) * 100, 1) if daily_limit > 0 else 0.0

    monthly_block = {
        "month": month_prefix,
        "limit_kg": monthly_limit,
        "used_kg": month_used,
        "remaining_kg": month_rem,
        "percent_used": month_pct,
        "status": _budget_status_label(month_pct),
        "breakdown": month_totals,
    }
    daily_block = {
        "date": today_str,
        "limit_kg": daily_limit,
        "used_kg": day_used,
        "remaining_kg": day_rem,
        "percent_used": day_pct,
        "status": _budget_status_label(day_pct),
        "breakdown": day_totals,
    }

    active = daily_block if period == "daily" else monthly_block
    return {
        "period": period,
        "month": month_prefix,
        "date": today_str,
        "limit_kg": active["limit_kg"],
        "used_kg": active["used_kg"],
        "remaining_kg": active["remaining_kg"],
        "percent_used": active["percent_used"],
        "status": active["status"],
        "breakdown": active["breakdown"],
        "daily": daily_block,
        "monthly": monthly_block,
    }


def sync_user_derived_records(user_id, user_record, month_key=None):
    """Recalculate and persist monthly summary, budget snapshot, and achievements."""
    target_month = month_key or datetime.now(timezone.utc).strftime("%Y-%m")
    entries = db.list_emissions(user_id)
    month_entries = [e for e in entries if str(e.get("date", "")).startswith(target_month)]

    totals = calculate_total_emissions(
        transport_kg=sum(float(e.get("emissions_kg", 0)) for e in month_entries if e.get("category") == "transport"),
        food_kg=sum(float(e.get("emissions_kg", 0)) for e in month_entries if e.get("category") == "food"),
        electricity_kg=sum(float(e.get("emissions_kg", 0)) for e in month_entries if e.get("category") == "electricity"),
    )

    # 1. Persist monthly calculated emission result
    summary = db.save_monthly_summary(user_id, target_month, {
        **totals,
        "entry_count": len(month_entries),
    })

    # 2. Persist current carbon budget snapshot (both daily and monthly)
    budget = db.save_budget(user_id, compute_budget_snapshot(entries, user_record))

    # 3. Evaluate and persist achievement records
    monthly_limit = float((user_record or {}).get("monthly_budget_kg", Config.DEFAULT_MONTHLY_BUDGET_KG))
    badge_result = evaluate_badges(entries, monthly_limit)
    stored_badges = db.save_achievements(user_id, badge_result["badges"])
    badge_result["badges"] = stored_badges

    return {
        "summary": summary,
        "budget": budget,
        "badges": badge_result,
    }
