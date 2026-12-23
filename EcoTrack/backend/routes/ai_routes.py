"""AI sustainability recommendation routes (/api/ai/*)."""

from datetime import datetime, timedelta, timezone
from flask import Blueprint, g, jsonify, request

from config import Config
from middleware.auth import require_auth
from services.ai_recommendations import generate_recommendations, is_configured
from services.database import db

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


@ai_bp.route("/recommendations", methods=["POST"])
@require_auth
def create_recommendations():
    """Generate and persist personalised AI sustainability recommendations."""
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()[:300] or None

    cutoff = (datetime.now(timezone.utc).date() - timedelta(days=180)).strftime("%Y-%m-%d")
    entries = db.list_emissions(g.user_id, start_date=cutoff)
    monthly_budget = float(g.current_user.get("monthly_budget_kg", Config.DEFAULT_MONTHLY_BUDGET_KG))
    region = g.current_user.get("electricity_region", Config.DEFAULT_ELECTRICITY_REGION)

    result = generate_recommendations(
        entries=entries,
        monthly_budget_kg=monthly_budget,
        electricity_region=region,
        user_question=question,
    )

    saved = db.save_recommendation({
        "user_id": g.user_id,
        "question": question,
        **result,
    })
    return jsonify({"recommendation": saved}), 201


@ai_bp.route("/recommendations", methods=["GET"])
@require_auth
def list_recommendations():
    """Return past recommendation sessions for the current user."""
    history = db.list_recommendations(g.user_id, limit=10)
    return jsonify({
        "history": history,
        "groq_configured": is_configured(),
    }), 200
