"""Authentication and user profile routes (/api/auth/*)."""

import re
from flask import Blueprint, g, jsonify, request

from config import Config
from middleware.auth import (
    create_access_token,
    hash_password,
    require_auth,
    sanitize_user,
    verify_password,
)
from services.database import db, db_manager
from services.emission_factors import ELECTRICITY_FACTORS
from services.sync_service import sync_user_derived_records

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/config", methods=["GET"])
def get_auth_config():
    """Let the frontend know whether Firebase Authentication is active."""
    return jsonify({
        "auth_mode": db_manager.auth_mode,
        "database_mode": db_manager.mode,
    }), 200


@auth_bp.route("/register", methods=["POST"])
def register():
    """Register a new user account (Firebase Auth via Admin SDK or local fallback)."""
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    region = str(data.get("electricity_region", Config.DEFAULT_ELECTRICITY_REGION)).strip().upper()

    if len(name) < 2 or len(name) > 80:
        return jsonify({"error": "Name must be between 2 and 80 characters."}), 400
    if not EMAIL_REGEX.match(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400
    if region not in ELECTRICITY_FACTORS:
        region = Config.DEFAULT_ELECTRICITY_REGION

    try:
        budget = float(data.get("monthly_budget_kg", Config.DEFAULT_MONTHLY_BUDGET_KG))
        if budget <= 0 or budget > 50_000:
            return jsonify({"error": "Monthly carbon budget must be between 1 and 50,000 kg CO2e."}), 400
    except (TypeError, ValueError):
        return jsonify({"error": "Monthly carbon budget must be a valid number."}), 400

    # When Firebase Auth is enabled, create the Auth account via Admin SDK
    if db_manager.auth_mode == "firebase_auth":
        fb_auth = db_manager.firebase_auth
        try:
            fb_user = fb_auth.create_user(email=email, password=password, display_name=name)
        except Exception as exc:
            msg = str(exc)
            if "EMAIL_EXISTS" in msg or "already exists" in msg.lower():
                return jsonify({"error": "An account with this email already exists."}), 409
            return jsonify({"error": f"Firebase registration failed: {msg}"}), 400

        try:
            user = db.create_user(
                {
                    "name": name,
                    "email": email,
                    "monthly_budget_kg": round(budget, 2),
                    "electricity_region": region,
                    "auth_provider": "firebase",
                },
                user_id=fb_user.uid,
            )
        except Exception:
            try:
                fb_auth.delete_user(fb_user.uid)
            except Exception:
                pass
            return jsonify({"error": "Could not create user profile in Firestore. Please try again."}), 500
        sync_user_derived_records(user["id"], user)
        return jsonify({
            "token": None,
            "user": sanitize_user(user),
            "message": "Account created in Firebase Authentication. Sign in with Firebase to obtain an ID token.",
        }), 201

    try:
        user = db.create_user({
            "name": name,
            "email": email,
            "password_hash": hash_password(password),
            "monthly_budget_kg": round(budget, 2),
            "electricity_region": region,
            "auth_provider": "local",
        })
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 409

    sync_user_derived_records(user["id"], user)
    token = create_access_token(user["id"], user["email"])
    return jsonify({"token": token, "user": sanitize_user(user)}), 201


@auth_bp.route("/sync", methods=["POST"])
@require_auth
def sync_firebase_profile():
    """Persist name, region, and monthly budget after Firebase Web SDK signup."""
    data = request.get_json(silent=True) or {}
    updates = {}

    if "name" in data:
        name = str(data["name"]).strip()
        if len(name) < 2 or len(name) > 80:
            return jsonify({"error": "Name must be between 2 and 80 characters."}), 400
        updates["name"] = name
    if "electricity_region" in data:
        region = str(data["electricity_region"]).strip().upper()
        if region not in ELECTRICITY_FACTORS:
            return jsonify({
                "error": f"Unsupported region. Choose from: {', '.join(ELECTRICITY_FACTORS)}."
            }), 400
        updates["electricity_region"] = region
    if "monthly_budget_kg" in data:
        try:
            budget = float(data["monthly_budget_kg"])
        except (TypeError, ValueError):
            return jsonify({"error": "Monthly carbon budget must be a valid number."}), 400
        if budget <= 0 or budget > 50_000:
            return jsonify({"error": "Monthly carbon budget must be between 1 and 50,000 kg CO2e."}), 400
        updates["monthly_budget_kg"] = round(budget, 2)

    user = db.update_user(g.user_id, updates) if updates else g.current_user
    sync_user_derived_records(g.user_id, user)
    return jsonify({"user": sanitize_user(user)}), 200


@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate an existing user and issue a local JWT token (fallback mode only)."""
    if db_manager.auth_mode == "firebase_auth":
        return jsonify({
            "error": (
                "Firebase Authentication is active on this server. "
                "Please sign in using Firebase Auth (Email/Password) and send the Firebase ID token."
            )
        }), 400

    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = db.get_user_by_email(email)
    if not user or not verify_password(user.get("password_hash", ""), password):
        return jsonify({"error": "Invalid email or password."}), 401

    token = create_access_token(user["id"], user["email"])
    return jsonify({"token": token, "user": sanitize_user(user)}), 200


@auth_bp.route("/me", methods=["GET"])
@require_auth
def get_me():
    """Return the currently authenticated user's profile."""
    return jsonify({"user": sanitize_user(g.current_user)}), 200


@auth_bp.route("/me", methods=["PUT"])
@require_auth
def update_me():
    """Update profile name, monthly carbon budget, or electricity grid region."""
    data = request.get_json(silent=True) or {}
    updates = {}

    if "name" in data:
        name = str(data["name"]).strip()
        if len(name) < 2 or len(name) > 80:
            return jsonify({"error": "Name must be between 2 and 80 characters."}), 400
        updates["name"] = name

    if "monthly_budget_kg" in data:
        try:
            budget = float(data["monthly_budget_kg"])
        except (TypeError, ValueError):
            return jsonify({"error": "Monthly carbon budget must be a valid number."}), 400
        if budget <= 0 or budget > 50_000:
            return jsonify({"error": "Monthly carbon budget must be between 1 and 50,000 kg CO2e."}), 400
        updates["monthly_budget_kg"] = round(budget, 2)

    if "daily_budget_kg" in data:
        try:
            daily_budget = float(data["daily_budget_kg"])
        except (TypeError, ValueError):
            return jsonify({"error": "Daily carbon budget must be a valid number."}), 400
        if daily_budget <= 0 or daily_budget > 5_000:
            return jsonify({"error": "Daily carbon budget must be between 1 and 5,000 kg CO2e."}), 400
        updates["daily_budget_kg"] = round(daily_budget, 2)

    if "budget_period" in data:
        period = str(data["budget_period"]).strip().lower()
        if period not in {"daily", "monthly"}:
            return jsonify({"error": "budget_period must be 'daily' or 'monthly'."}), 400
        updates["budget_period"] = period

    if "electricity_region" in data:
        region = str(data["electricity_region"]).strip().upper()
        if region not in ELECTRICITY_FACTORS:
            return jsonify({
                "error": f"Unsupported region. Choose from: {', '.join(ELECTRICITY_FACTORS)}."
            }), 400
        updates["electricity_region"] = region

    if not updates:
        return jsonify({"error": "No valid fields provided to update."}), 400

    updated = db.update_user(g.user_id, updates)
    if any(k in updates for k in ("monthly_budget_kg", "daily_budget_kg", "budget_period")):
        sync_user_derived_records(g.user_id, updated)
    return jsonify({"user": sanitize_user(updated)}), 200
