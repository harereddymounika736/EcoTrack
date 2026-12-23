"""AI-powered personalised sustainability recommendations using the Groq Python SDK.

Uses the official `groq` Python SDK (`Groq(api_key=Config.GROQ_API_KEY)`) with the
configured model (default: llama-3.3-70b-versatile). The API key is read strictly
from backend environment variables and is never exposed to the frontend.

If GROQ_API_KEY is not configured or the Groq service is unavailable, EcoTrack
returns clearly labelled rule-based fallback recommendations grounded strictly in
the user's actual logged activity data (no invented activities, and no guarantee
of estimated reductions).
"""

import json
import logging
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from config import Config

logger = logging.getLogger(__name__)

ESTIMATE_DISCLAIMER = (
    "Estimated emission reductions are approximate illustrations based on typical "
    "lifestyle changes and are not guaranteed."
)


def is_configured():
    """Return True when GROQ_API_KEY is set in backend environment variables."""
    return bool(Config.GROQ_API_KEY)


def _parse_entry_date(date_str):
    try:
        return datetime.strptime(str(date_str)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def _sum_categories(entries):
    totals = {"transport": 0.0, "food": 0.0, "electricity": 0.0}
    for entry in entries:
        cat = str(entry.get("category", "")).strip().lower()
        kg = float(entry.get("emissions_kg", 0) or 0)
        if cat in totals:
            totals[cat] += kg
    total_kg = sum(totals.values())
    return {
        "transport": round(totals["transport"], 2),
        "food": round(totals["food"], 2),
        "electricity": round(totals["electricity"], 2),
        "total_kg": round(total_kg, 2),
        "entry_count": len(entries),
    }


def _summarize_user_emissions(entries, monthly_budget_kg, electricity_region, reference_date=None):
    """Build a compact factual footprint & trend profile from real logged entries.

    Never fabricates activity data: periods with zero logs explicitly report
    `entry_count: 0` and trend direction `insufficient_data` when there is no
    prior-period data to compare against.
    """
    today = reference_date or datetime.now(timezone.utc).date()
    current_start = today - timedelta(days=29)
    prev_end = current_start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=29)

    current_entries = []
    previous_entries = []
    monthly_buckets = defaultdict(lambda: {"transport": 0.0, "food": 0.0, "electricity": 0.0, "total_kg": 0.0, "entry_count": 0})
    by_subcategory = defaultdict(lambda: {"category": "", "emissions_kg": 0.0, "quantity": 0.0, "unit": "", "label": ""})

    for entry in entries:
        d = _parse_entry_date(entry.get("date"))
        if d is None:
            continue
        cat = str(entry.get("category", "other")).strip().lower()
        kg = float(entry.get("emissions_kg", 0) or 0)

        # Group actual logged entries into calendar months (only months that have data)
        month_key = d.strftime("%Y-%m")
        m_bucket = monthly_buckets[month_key]
        if cat in {"transport", "food", "electricity"}:
            m_bucket[cat] += kg
        m_bucket["total_kg"] += kg
        m_bucket["entry_count"] += 1

        if current_start <= d <= today:
            current_entries.append(entry)
            sub_key = f"{cat}:{entry.get('subcategory', 'unknown')}"
            bucket = by_subcategory[sub_key]
            bucket["category"] = cat
            bucket["emissions_kg"] += kg
            bucket["quantity"] += float(entry.get("quantity", 0) or 0)
            bucket["unit"] = entry.get("unit", "")
            bucket["label"] = entry.get("label", entry.get("subcategory", "Unknown"))
        elif prev_start <= d <= prev_end:
            previous_entries.append(entry)

    current_totals = _sum_categories(current_entries)
    prev_totals = _sum_categories(previous_entries)

    # Trend comparison strictly derived from real logged periods
    if current_totals["entry_count"] == 0 and prev_totals["entry_count"] == 0:
        trend_direction = "insufficient_data"
        change_kg = None
        change_percent = None
    elif prev_totals["entry_count"] == 0:
        trend_direction = "no_previous_period_data"
        change_kg = None
        change_percent = None
    else:
        change_kg = round(current_totals["total_kg"] - prev_totals["total_kg"], 2)
        if prev_totals["total_kg"] > 0:
            change_percent = round((change_kg / prev_totals["total_kg"]) * 100, 1)
        else:
            change_percent = None
        if abs(change_kg) < 0.5:
            trend_direction = "stable"
        elif change_kg > 0:
            trend_direction = "increasing"
        else:
            trend_direction = "decreasing"

    by_category = {
        "transport": current_totals["transport"],
        "food": current_totals["food"],
        "electricity": current_totals["electricity"],
    }
    non_zero_cats = {k: v for k, v in by_category.items() if v > 0}
    top_category = max(non_zero_cats, key=non_zero_cats.get) if non_zero_cats else "none"

    top_activities = sorted(
        by_subcategory.values(), key=lambda x: x["emissions_kg"], reverse=True
    )[:5]

    recent_months = [
        {
            "month": mk,
            "transport": round(vals["transport"], 2),
            "food": round(vals["food"], 2),
            "electricity": round(vals["electricity"], 2),
            "total_kg": round(vals["total_kg"], 2),
            "entry_count": vals["entry_count"],
        }
        for mk, vals in sorted(monthly_buckets.items())[-6:]
    ]

    budget = round(float(monthly_budget_kg), 2)
    total_kg = current_totals["total_kg"]

    return {
        "period_days": 30,
        "period_start": current_start.isoformat(),
        "period_end": today.isoformat(),
        "total_kg": total_kg,
        "entry_count": current_totals["entry_count"],
        "monthly_budget_kg": budget,
        "budget_remaining_kg": round(budget - total_kg, 2),
        "electricity_region": electricity_region,
        "top_category": top_category,
        "by_category": by_category,
        "trends": {
            "direction": trend_direction,
            "previous_30_days": {
                "period_start": prev_start.isoformat(),
                "period_end": prev_end.isoformat(),
                "transport": prev_totals["transport"],
                "food": prev_totals["food"],
                "electricity": prev_totals["electricity"],
                "total_kg": prev_totals["total_kg"],
                "entry_count": prev_totals["entry_count"],
            },
            "change_kg": change_kg,
            "change_percent": change_percent,
            "logged_monthly_history": recent_months,
        },
        "top_activities": [
            {
                "category": a["category"],
                "label": a["label"],
                "quantity": round(a["quantity"], 2),
                "unit": a["unit"],
                "emissions_kg": round(a["emissions_kg"], 2),
            }
            for a in top_activities
        ],
    }


def _extract_json_object(text):
    """Safely extract a JSON object from an LLM response string."""
    cleaned = (text or "").strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        brace_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                return None
    return None


def _build_trend_sentence(trends):
    direction = trends.get("direction")
    if direction == "increasing" and trends.get("change_kg") is not None:
        pct = f" ({trends['change_percent']:+.1f}%)" if trends.get("change_percent") is not None else ""
        return f"Compared to the prior 30 days, your logged emissions increased by {trends['change_kg']:.1f} kg CO₂e{pct}."
    if direction == "decreasing" and trends.get("change_kg") is not None:
        pct = f" ({trends['change_percent']:.1f}%)" if trends.get("change_percent") is not None else ""
        return f"Compared to the prior 30 days, your logged emissions decreased by {abs(trends['change_kg']):.1f} kg CO₂e{pct}."
    if direction == "stable":
        return "Compared to the prior 30 days, your logged emissions remained relatively stable."
    if direction == "no_previous_period_data":
        return "No earlier 30-day activity logs exist yet, so a period-over-period trend cannot be calculated."
    return "No recent emission trend is available yet until activities are logged across multiple periods."


def _build_rule_based_fallback(profile, user_question=None, notice=None):
    """Generate 3–5 clearly labelled fallback recommendations from actual logged data."""
    recommendations = []
    by_cat = profile["by_category"]
    top_acts = profile["top_activities"]
    top_labels = " ".join(a["label"].lower() for a in top_acts)
    trends = profile["trends"]

    # Transportation suggestions (only tailored to logged transport activities)
    if by_cat.get("transport", 0) > 0:
        if "petrol" in top_labels or "diesel" in top_labels:
            recommendations.append({
                "title": "Shift Short Solo Car Trips to Transit, Rail, or Carpooling",
                "category": "transport",
                "impact_level": "High",
                "why_it_matters": (
                    f"Transportation accounts for {by_cat['transport']:.1f} kg CO₂e of your last "
                    "30 days of logged emissions, and fossil-fuel solo car trips produce higher "
                    "per-passenger tailpipe emissions than shared transit."
                ),
                "estimated_reduction_kg": round(by_cat["transport"] * 0.25, 1),
                "action_steps": [
                    "Replace 1–2 solo car trips per week with metro, train, or local bus where available.",
                    "Carpool on recurring routes to split emissions per passenger.",
                    "Walk or cycle for short errands under 3 km.",
                ],
            })
        elif "flight" in top_labels:
            recommendations.append({
                "title": "Replace Short-Haul Flights with Rail Where Practical",
                "category": "transport",
                "impact_level": "High",
                "why_it_matters": (
                    f"Flights contributed to your {by_cat['transport']:.1f} kg CO₂e transport footprint; "
                    "short-haul aviation has a much higher per-km impact than ground rail."
                ),
                "estimated_reduction_kg": round(by_cat["transport"] * 0.2, 1),
                "action_steps": [
                    "Choose rail for regional trips where travel time is comparable.",
                    "Combine multiple trips or use video meetings for non-essential travel.",
                ],
            })
        else:
            recommendations.append({
                "title": "Keep Building Low-Carbon Commuting Habits",
                "category": "transport",
                "impact_level": "Medium",
                "why_it_matters": (
                    f"Your logged transportation total is {by_cat['transport']:.1f} kg CO₂e. "
                    "Maintaining shared or zero-tailpipe modes helps keep mobility emissions low."
                ),
                "estimated_reduction_kg": round(by_cat["transport"] * 0.1, 1),
                "action_steps": [
                    "Combine errands into one trip to avoid unnecessary extra kilometres.",
                    "Continue prioritising public transit, cycling, walking, or EV trips.",
                ],
            })

    # Food suggestions
    if by_cat.get("food", 0) > 0:
        if any(k in top_labels for k in ("beef", "lamb", "cheese")):
            recommendations.append({
                "title": "Swap Select High-Impact Meat or Cheese Meals for Plant Proteins",
                "category": "food",
                "impact_level": "High",
                "why_it_matters": (
                    f"Food accounts for {by_cat['food']:.1f} kg CO₂e in your logged data, and "
                    "ruminant meat and aged dairy carry high lifecycle emissions per kilogram."
                ),
                "estimated_reduction_kg": round(by_cat["food"] * 0.25, 1),
                "action_steps": [
                    "Try substituting 1–2 beef, lamb, or heavy cheese meals per week with lentils, pulses, or tofu.",
                    "Store leftovers promptly to avoid wasting higher-footprint ingredients.",
                ],
            })
        else:
            recommendations.append({
                "title": "Plan Plant-Forward Meals and Minimise Food Waste",
                "category": "food",
                "impact_level": "Medium",
                "why_it_matters": (
                    f"Your logged food emissions total {by_cat['food']:.1f} kg CO₂e. "
                    "Preventing food waste and choosing lower-impact proteins steadily reduces lifecycle emissions."
                ),
                "estimated_reduction_kg": round(by_cat["food"] * 0.15, 1),
                "action_steps": [
                    "Include beans, lentils, peas, and seasonal vegetables in weekly meal plans.",
                    "Check fridge inventory before shopping so edible food is not discarded.",
                ],
            })

    # Household electricity suggestions
    if by_cat.get("electricity", 0) > 0:
        recommendations.append({
            "title": "Lower Everyday Household Electricity Consumption",
            "category": "electricity",
            "impact_level": "High" if profile["electricity_region"] == "IN" else "Medium",
            "why_it_matters": (
                f"Household electricity represents {by_cat['electricity']:.1f} kg CO₂e of your "
                f"logged footprint ({profile['electricity_region']} grid). Cutting wasted kWh directly "
                "reduces grid demand and utility costs."
            ),
            "estimated_reduction_kg": round(by_cat["electricity"] * 0.15, 1),
            "action_steps": [
                "Set cooling 1–2°C higher and pair air-conditioning with ceiling fans.",
                "Turn off standby power strips for chargers, monitors, and entertainment devices overnight.",
                "Use LED bulbs and wash laundry on cold cycles where suitable.",
            ],
        })

    # Ensure at least 3 useful category-specific suggestions without inventing user logs
    existing_cats = {r["category"] for r in recommendations}
    general_pool = [
        {
            "title": "Track All Three Emission Categories Consistently",
            "category": "general",
            "impact_level": "Medium",
            "why_it_matters": (
                "EcoTrack only analyzes activities you actually log. Recording transport, food, "
                "and electricity regularly makes trends and budget comparisons much more accurate."
            ),
            "estimated_reduction_kg": 0.0,
            "action_steps": [
                "Log one week of commutes under Transportation.",
                "Add main meals under Food Consumption and your latest kWh reading under Household Energy.",
                "Review weekly trends in Emission History to spot your biggest real lever.",
            ],
        },
        {
            "title": "Try One Low-Carbon Commute Day per Week",
            "category": "transport",
            "impact_level": "Medium",
            "why_it_matters": (
                "Choosing walking, cycling, or public transit once a week is an achievable habit "
                "that can lower recurring travel emissions over time."
            ),
            "estimated_reduction_kg": 0.0,
            "action_steps": [
                "Pick one day each week for transit, carpooling, walking, or cycling.",
                "Log the trip in EcoTrack to measure your actual impact.",
            ],
        },
        {
            "title": "Explore One Plant-Based Meal Day Each Week",
            "category": "food",
            "impact_level": "Medium",
            "why_it_matters": (
                "Plant-based staples like pulses, tofu, and vegetables generally have lower "
                "supply-chain emissions than animal-based alternatives."
            ),
            "estimated_reduction_kg": 0.0,
            "action_steps": [
                "Replace one meat-heavy meal with beans, lentils, chickpeas, or tofu.",
                "Compare the logged kg CO₂e directly inside the Food tracker.",
            ],
        },
        {
            "title": "Run a Quick Home Standby-Power Check",
            "category": "electricity",
            "impact_level": "Low",
            "why_it_matters": (
                "Small always-on appliances and inefficient lighting quietly add to household "
                "electricity use over the course of a month."
            ),
            "estimated_reduction_kg": 0.0,
            "action_steps": [
                "Unplug idle chargers and switch off unused devices at the wall socket.",
                "Prioritise daylighting and LED bulbs in rooms used most often.",
            ],
        },
    ]

    for candidate in general_pool:
        if len(recommendations) >= 3:
            break
        if candidate["category"] not in existing_cats or candidate["category"] == "general":
            recommendations.append(candidate)
            existing_cats.add(candidate["category"])

    # Build factual summary
    if profile["entry_count"] == 0:
        summary = (
            "No activities have been logged in the last 30 days, so no personal emission "
            "totals exist yet. Here are starter category-specific suggestions — log real "
            "activities to unlock fully tailored insights."
        )
    else:
        status = (
            "within your monthly carbon budget"
            if profile["budget_remaining_kg"] >= 0
            else f"{abs(profile['budget_remaining_kg']):.1f} kg above your monthly carbon budget"
        )
        summary = (
            f"Based on {profile['entry_count']} logged activity(ies) in the last 30 days "
            f"totaling {profile['total_kg']:.1f} kg CO₂e "
            f"(Transport: {by_cat['transport']:.1f} kg, Food: {by_cat['food']:.1f} kg, "
            f"Household Energy: {by_cat['electricity']:.1f} kg), you are currently {status}. "
            f"{_build_trend_sentence(trends)}"
        )

    if user_question:
        summary += (
            f" (Your question '{user_question}' could not be answered by Groq AI right now; "
            "these are fallback recommendations based on your logged data.)"
        )

    return {
        "summary": summary,
        "recommendations": recommendations[:5],
        "provider": "rule_based_fallback",
        "is_fallback": True,
        "model": None,
        "disclaimer": ESTIMATE_DISCLAIMER,
        "notice": notice or (
            "Fallback Recommendations: Groq AI is not configured. Showing local "
            "rule-based suggestions based strictly on your logged activities."
        ),
        "profile_snapshot": profile,
    }


def _sanitize_for_log(text):
    """Scrub API keys from diagnostic error strings before writing to server logs."""
    msg = str(text or "")
    if Config.GROQ_API_KEY:
        msg = msg.replace(Config.GROQ_API_KEY, "[REDACTED]")
    return msg[:400]


def _extract_groq_error_code(exc):
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return err.get("code") or err.get("type")
    return None


def _friendly_groq_error_notice(exc):
    """Map Groq SDK exceptions to safe, friendly user-facing messages."""
    name = exc.__class__.__name__
    if name == "AuthenticationError":
        return (
            "The AI recommendation service is currently unavailable due to an authentication "
            "configuration issue. Showing clearly labelled fallback recommendations instead."
        )
    if name == "RateLimitError":
        return (
            "The AI recommendation service is temporarily busy. Please try again in a moment. "
            "Showing clearly labelled fallback recommendations in the meantime."
        )
    if name == "NotFoundError":
        return (
            "The configured AI model is currently unavailable on Groq. "
            "Showing clearly labelled fallback recommendations instead."
        )
    if name in {"APITimeoutError", "TimeoutError"}:
        return (
            "The AI recommendation service took too long to respond. "
            "Showing clearly labelled fallback recommendations instead."
        )
    if name in {"APIConnectionError", "ConnectionError"}:
        return (
            "The AI recommendation service is temporarily unreachable. "
            "Showing clearly labelled fallback recommendations instead."
        )
    if name == "ModuleNotFoundError":
        return (
            "The Groq Python SDK is not installed on the server. "
            "Showing clearly labelled fallback recommendations instead."
        )
    return (
        "The AI recommendation service is temporarily unavailable. "
        "Showing clearly labelled fallback recommendations instead."
    )


def _create_groq_completion(client, messages, use_json_mode=True):
    """Call Groq chat completions with parameters tuned for the configured model."""
    kwargs = {
        "model": Config.GROQ_MODEL,
        "messages": messages,
        "temperature": 0.35,
        "max_completion_tokens": 2048,
    }
    # Reasoning models (e.g., openai/gpt-oss-120b) can exhaust token budgets on
    # hidden reasoning before emitting JSON; keep reasoning effort low for fast,
    # reliable structured responses.
    if Config.GROQ_MODEL.lower().startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = "low"
    if use_json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    return client.chat.completions.create(**kwargs)


def generate_recommendations(
    entries,
    monthly_budget_kg=250.0,
    electricity_region="IN",
    user_question=None,
    reference_date=None,
):
    """Generate 3–5 personalised sustainability recommendations via the Groq Python SDK."""
    profile = _summarize_user_emissions(
        entries,
        monthly_budget_kg,
        electricity_region,
        reference_date=reference_date,
    )

    if not is_configured():
        return _build_rule_based_fallback(
            profile,
            user_question=user_question,
            notice=(
                "Fallback Recommendations: GROQ_API_KEY is not configured in backend/.env. "
                "Showing clearly labelled local suggestions based on your logged data."
            ),
        )

    system_prompt = (
        "You are EcoTrack AI, a factual, encouraging sustainability advisor. "
        "Analyze ONLY the user's actual logged carbon footprint data provided below, "
        "including transportation emissions, food emissions, household energy emissions, "
        "total emissions, and previous emission trends. "
        "STRICT RULES:\n"
        "- Do NOT invent or assume any user activities, habits, appliances, or historical trends not present in the JSON.\n"
        "- If entry_count is 0 or previous trend data is missing, state that honestly.\n"
        "- Do NOT claim that estimated emission reductions are guaranteed; frame them as approximate potential estimates.\n"
        "- Return 3 to 5 practical, category-specific recommendations.\n"
        "- Reply ONLY with a valid JSON object matching this exact schema:\n"
        "{\n"
        '  "summary": "2-3 concise sentences summarizing their actual totals, biggest category, and trend",\n'
        '  "recommendations": [\n'
        "    {\n"
        '      "title": "Actionable short title",\n'
        '      "category": "transport" | "food" | "electricity" | "general",\n'
        '      "impact_level": "High" | "Medium" | "Low",\n'
        '      "why_it_matters": "1-2 concise sentences explaining why this matters given their real footprint",\n'
        '      "estimated_reduction_kg": <non-negative approximate monthly estimate or 0 if no baseline logged>,\n'
        '      "action_steps": ["practical step 1", "practical step 2", "practical step 3"]\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    user_prompt = (
        "User actual carbon footprint summary and emission trends:\n"
        f"{json.dumps(profile, indent=2)}"
    )
    if user_question:
        user_prompt += f"\n\nSpecific user question: {user_question.strip()}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    try:
        from groq import Groq

        client = Groq(api_key=Config.GROQ_API_KEY, timeout=25.0, max_retries=1)
        try:
            completion = _create_groq_completion(client, messages, use_json_mode=True)
        except Exception as first_exc:
            err_code = _extract_groq_error_code(first_exc)
            if first_exc.__class__.__name__ == "BadRequestError" and err_code == "json_validate_failed":
                logger.warning(
                    "Groq JSON mode validation failed (model=%s, code=%s). Retrying without strict response_format.",
                    Config.GROQ_MODEL,
                    err_code,
                )
                completion = _create_groq_completion(client, messages, use_json_mode=False)
            else:
                raise

        content = completion.choices[0].message.content if completion.choices else ""
        parsed = _extract_json_object(content)
        if not parsed or not isinstance(parsed.get("recommendations"), list) or len(parsed["recommendations"]) < 3:
            logger.warning(
                "Groq returned non-JSON or fewer than 3 recommendations (model=%s, finish_reason=%s, content_len=%d).",
                Config.GROQ_MODEL,
                completion.choices[0].finish_reason if completion.choices else None,
                len(content or ""),
            )
            return _build_rule_based_fallback(
                profile,
                user_question=user_question,
                notice=(
                    "The AI recommendation service returned an incomplete response. "
                    "Showing clearly labelled fallback recommendations instead."
                ),
            )

        normalized = []
        for item in parsed["recommendations"][:5]:
            if not isinstance(item, dict):
                continue
            try:
                est = max(0.0, round(float(item.get("estimated_reduction_kg", 0) or 0), 1))
            except (TypeError, ValueError):
                est = 0.0
            cat = str(item.get("category", "general")).strip().lower()
            if cat not in {"transport", "food", "electricity", "general"}:
                cat = "general"
            impact = str(item.get("impact_level", "Medium")).strip().capitalize()
            if impact not in {"High", "Medium", "Low"}:
                impact = "Medium"
            steps = item.get("action_steps") or []
            if isinstance(steps, str):
                steps = [steps]
            why = str(item.get("why_it_matters", "")).strip()
            if not why:
                why = "Reducing emissions in this area helps lower your overall carbon footprint over time."
            normalized.append({
                "title": str(item.get("title", "Sustainability Action")).strip()[:120],
                "category": cat,
                "impact_level": impact,
                "why_it_matters": why[:300],
                "estimated_reduction_kg": est,
                "action_steps": [str(s).strip() for s in steps[:4] if str(s).strip()],
            })

        if len(normalized) < 3:
            return _build_rule_based_fallback(
                profile,
                user_question=user_question,
                notice=(
                    "The AI recommendation service returned an incomplete response. "
                    "Showing clearly labelled fallback recommendations instead."
                ),
            )

        return {
            "summary": str(parsed.get("summary", "Here are your personalised sustainability recommendations.")).strip(),
            "recommendations": normalized[:5],
            "provider": "groq_ai",
            "is_fallback": False,
            "model": Config.GROQ_MODEL,
            "disclaimer": ESTIMATE_DISCLAIMER,
            "notice": None,
            "profile_snapshot": profile,
        }
    except Exception as exc:
        logger.warning(
            "Groq SDK error (model=%s, type=%s, status=%s, code=%s): %s. Returning labelled fallback recommendations.",
            Config.GROQ_MODEL,
            exc.__class__.__name__,
            getattr(exc, "status_code", None),
            _extract_groq_error_code(exc),
            _sanitize_for_log(exc),
        )
        return _build_rule_based_fallback(
            profile,
            user_question=user_question,
            notice=_friendly_groq_error_notice(exc),
        )
