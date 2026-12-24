"""Authentication middleware supporting Firebase ID Tokens and local JWT fallback.

When Firebase Admin SDK is configured:
  - Clients sign in via Firebase Authentication (Email/Password) and send the
    Firebase ID token in `Authorization: Bearer <idToken>`.
  - Flask verifies the signature, expiry, and issuer using
    `firebase_admin.auth.verify_id_token(token)` and extracts the trusted `uid`.
  - If a valid Firebase user accesses EcoTrack for the first time, their
    profile document at `users/{uid}` is created automatically.

When Firebase credentials are not yet configured:
  - Falls back seamlessly to salted Werkzeug password hashes + signed local JWTs.
"""

from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from services.database import db, db_manager


def hash_password(plain_password):
    """Hash a plaintext password using Werkzeug's salted PBKDF2/scrypt hash."""
    return generate_password_hash(plain_password)


def verify_password(password_hash, plain_password):
    """Verify a plaintext password against a stored Werkzeug hash."""
    return check_password_hash(password_hash, plain_password)


def create_access_token(user_id, email):
    """Issue a signed local JWT (used when Firebase Auth is not configured)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=Config.JWT_EXPIRES_HOURS)).timestamp()),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def sanitize_user(user_record):
    """Strip sensitive fields (like password_hash) before returning user JSON."""
    if not user_record:
        return None
    monthly_budget = float(user_record.get("monthly_budget_kg", Config.DEFAULT_MONTHLY_BUDGET_KG))
    raw_daily = user_record.get("daily_budget_kg")
    daily_budget = float(raw_daily) if raw_daily is not None else round(monthly_budget / 30.0, 2)
    budget_period = str(user_record.get("budget_period", "monthly")).lower()
    if budget_period not in {"daily", "monthly"}:
        budget_period = "monthly"
    return {
        "id": user_record.get("id"),
        "name": user_record.get("name"),
        "email": user_record.get("email"),
        "monthly_budget_kg": monthly_budget,
        "daily_budget_kg": daily_budget,
        "budget_period": budget_period,
        "electricity_region": user_record.get("electricity_region", Config.DEFAULT_ELECTRICITY_REGION),
        "auth_provider": user_record.get("auth_provider", "local"),
        "created_at": user_record.get("created_at"),
    }


def _verify_firebase_token(token):
    """Verify a Firebase Auth ID token using the Firebase Admin SDK."""
    fb_auth = db_manager.firebase_auth
    if not fb_auth:
        return None, "Firebase Authentication is not initialized."
    try:
        decoded = fb_auth.verify_id_token(token)
        return decoded, None
    except Exception as exc:
        err_name = exc.__class__.__name__
        if err_name == "ExpiredIdTokenError":
            return None, "Your Firebase session has expired. Please sign in again."
        if err_name == "RevokedIdTokenError":
            return None, "Your Firebase session was revoked. Please sign in again."
        if err_name == "InvalidIdTokenError":
            return None, "Invalid Firebase authentication token."
        return None, "Unable to verify Firebase authentication token."


def _get_or_create_firebase_user(decoded):
    """Ensure a Firestore profile document exists for a verified Firebase Auth UID."""
    uid = decoded["uid"]
    email = (decoded.get("email") or "").lower()
    user = db.get_user_by_id(uid)
    if user:
        if email and not user.get("email"):
            user = db.update_user(uid, {"email": email}) or user
        return user

    name = decoded.get("name") or (email.split("@")[0] if email else "EcoTrack User")
    return db.create_user(
        {
            "name": name,
            "email": email,
            "monthly_budget_kg": Config.DEFAULT_MONTHLY_BUDGET_KG,
            "electricity_region": Config.DEFAULT_ELECTRICITY_REGION,
            "auth_provider": "firebase",
        },
        user_id=uid,
    )


def require_auth(fn):
    """Decorator authenticating requests via Firebase ID token (preferred) or local JWT."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Authentication required. Please log in."}), 401

        token = auth_header.split(" ", 1)[1].strip()
        if not token:
            return jsonify({"error": "Authentication token is missing."}), 401

        # 1. Preferred: Firebase Authentication ID Token verification via Admin SDK
        if db_manager.auth_mode == "firebase_auth":
            decoded, fb_err = _verify_firebase_token(token)
            if decoded:
                g.user_id = decoded["uid"]
                g.current_user = _get_or_create_firebase_user(decoded)
                return fn(*args, **kwargs)
            return jsonify({"error": fb_err or "Invalid or expired Firebase authentication token."}), 401

        # 2. Local development fallback: signed JWT
        try:
            payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Your session has expired. Please log in again."}), 401
        except jwt.InvalidTokenError:
            # Diagnose Firebase RS256 ID token sent to a server without Admin SDK (still rejects 401)
            try:
                header = jwt.get_unverified_header(token)
            except jwt.InvalidTokenError:
                header = {}
            if header.get("alg") == "RS256":
                return jsonify({
                    "error": (
                        "Server authentication mismatch: received a Firebase ID token, "
                        "but Firebase Admin SDK is not active on this backend. "
                        "Configure FIREBASE_CREDENTIALS_PATH or FIREBASE_SERVICE_ACCOUNT_JSON on the server."
                    )
                }), 401
            return jsonify({"error": "Invalid authentication token."}), 401

        user_id = payload.get("sub")
        user = db.get_user_by_id(user_id)
        if not user:
            return jsonify({"error": "User account not found."}), 401

        g.user_id = user_id
        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper
