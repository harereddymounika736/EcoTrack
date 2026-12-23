"""Achievement badge evaluation engine based on real user activity.

Every badge uses transparent, deterministic rules evaluated strictly against
recorded user entries stored in Firestore (or local JSON fallback).
"""

from datetime import datetime, timedelta, timezone


BADGE_DEFINITIONS = [
    {
        "id": "green_beginner",
        "title": "Green Beginner",
        "description": "Log your very first carbon emission activity.",
        "category": "Milestone",
        "icon": "sprout",
        "color": "emerald",
        "target": 1,
        "unit": "log",
    },
    {
        "id": "energy_saver",
        "title": "Energy Saver",
        "description": "Log household electricity at least 3 times with an average of 15 kWh or less per log.",
        "category": "Electricity",
        "icon": "zap",
        "color": "amber",
        "target": 3,
        "unit": "logs",
    },
    {
        "id": "sustainable_traveller",
        "title": "Sustainable Traveller",
        "description": "Log 3 eco-friendly trips (walking, bicycle, EV, train, or metro).",
        "category": "Transport",
        "icon": "bike",
        "color": "emerald",
        "target": 3,
        "unit": "trips",
    },
    {
        "id": "eco_warrior",
        "title": "Eco Warrior",
        "description": "Stay within your active monthly carbon budget with at least 5 activities logged this month.",
        "category": "Budget",
        "icon": "shield",
        "color": "emerald",
        "target": 5,
        "unit": "monthly logs",
    },
    {
        "id": "consistency_champion",
        "title": "Consistency Champion",
        "description": "Log activities on 3 consecutive days.",
        "category": "Consistency",
        "icon": "flame",
        "color": "orange",
        "target": 3,
        "unit": "days",
    },
    {
        "id": "full_spectrum",
        "title": "Full Spectrum",
        "description": "Track all 3 categories: Transport, Food, and Electricity.",
        "category": "Habits",
        "icon": "layers",
        "color": "green",
        "target": 3,
        "unit": "categories",
    },
    {
        "id": "plant_forward",
        "title": "Plant-Forward Eater",
        "description": "Log 5 low-carbon plant-based food entries.",
        "category": "Food",
        "icon": "leaf",
        "color": "lime",
        "target": 5,
        "unit": "entries",
    },
    {
        "id": "consistent_tracker",
        "title": "Consistent Tracker",
        "description": "Record at least 10 emission activities.",
        "category": "Milestone",
        "icon": "chart",
        "color": "teal",
        "target": 10,
        "unit": "logs",
    },
]

GREEN_TRANSPORT_MODES = {"walking", "bicycle", "car_electric", "train", "metro"}
PLANT_BASED_FOODS = {
    "tofu", "pulses", "peas", "nuts", "soy_milk",
    "potatoes", "tomatoes", "root_vegetables", "bananas",
    "apples", "citrus_fruit", "wheat_bread",
}
ENERGY_SAVER_MAX_AVG_KWH = 15.0


def _compute_max_streak(date_strings):
    """Return longest consecutive-day logging streak from YYYY-MM-DD strings."""
    parsed = set()
    for ds in date_strings:
        try:
            parsed.add(datetime.strptime(ds[:10], "%Y-%m-%d").date())
        except (TypeError, ValueError):
            continue
    if not parsed:
        return 0

    sorted_days = sorted(parsed)
    best = current = 1
    for i in range(1, len(sorted_days)):
        if sorted_days[i] == sorted_days[i - 1] + timedelta(days=1):
            current += 1
            best = max(best, current)
        else:
            current = 1
    return best


def evaluate_badges(entries, monthly_budget_kg, reference_date=None):
    """Compute earned status and progress for every achievement badge."""
    total_logs = len(entries)
    categories_used = {e.get("category") for e in entries if e.get("category")}
    green_trips = sum(
        1 for e in entries
        if e.get("category") == "transport" and e.get("subcategory") in GREEN_TRANSPORT_MODES
    )
    plant_entries = sum(
        1 for e in entries
        if e.get("category") == "food" and e.get("subcategory") in PLANT_BASED_FOODS
    )

    electricity_entries = [e for e in entries if e.get("category") == "electricity"]
    electricity_logs = len(electricity_entries)
    avg_kwh = (
        sum(float(e.get("quantity", 0) or 0) for e in electricity_entries) / electricity_logs
        if electricity_logs > 0
        else None
    )
    energy_saver_earned = (
        electricity_logs >= 3 and avg_kwh is not None and avg_kwh <= ENERGY_SAVER_MAX_AVG_KWH
    )

    max_streak = _compute_max_streak([e.get("date", "") for e in entries])

    # Current month budget check
    today = reference_date or datetime.now(timezone.utc).date()
    month_prefix = today.strftime("%Y-%m")
    month_entries = [e for e in entries if str(e.get("date", "")).startswith(month_prefix)]
    month_total_kg = sum(float(e.get("emissions_kg", 0) or 0) for e in month_entries)
    limit_kg = float(monthly_budget_kg or 250.0)
    under_budget = month_total_kg <= limit_kg

    progress_map = {
        "green_beginner": (total_logs, total_logs >= 1),
        "energy_saver": (electricity_logs, energy_saver_earned),
        "sustainable_traveller": (green_trips, green_trips >= 3),
        "eco_warrior": (len(month_entries), len(month_entries) >= 5 and under_budget),
        "consistency_champion": (max_streak, max_streak >= 3),
        "full_spectrum": (len(categories_used), len(categories_used) >= 3),
        "plant_forward": (plant_entries, plant_entries >= 5),
        "consistent_tracker": (total_logs, total_logs >= 10),
    }

    results = []
    for badge in BADGE_DEFINITIONS:
        current, earned = progress_map[badge["id"]]
        target = badge["target"]
        pct = min(100, round((current / target) * 100)) if target else 0
        extra_note = None

        if badge["id"] == "energy_saver" and electricity_logs > 0:
            if electricity_logs >= 3 and avg_kwh > ENERGY_SAVER_MAX_AVG_KWH:
                extra_note = (
                    f"Average is {avg_kwh:.1f} kWh/log — keep it at or below "
                    f"{ENERGY_SAVER_MAX_AVG_KWH:.0f} kWh to unlock."
                )
            elif not earned:
                extra_note = f"Current average: {avg_kwh:.1f} kWh/log."

        if badge["id"] == "eco_warrior" and len(month_entries) >= 5 and not under_budget:
            extra_note = (
                f"Currently over monthly budget ({month_total_kg:.1f} / {limit_kg:.1f} kg)."
            )

        results.append({
            **badge,
            "current": min(current, target) if earned else current,
            "progress_percent": 100 if earned else pct,
            "earned": earned,
            "note": extra_note,
        })

    earned_count = sum(1 for b in results if b["earned"])
    return {
        "badges": results,
        "earned_count": earned_count,
        "total_count": len(results),
        "max_streak_days": max_streak,
    }
