"""Database layer using Firebase Admin SDK (Firestore) with local JSON fallback.

Firestore schema (strictly scoped per user under `users/{uid}`):
  - users/{uid}                        -> User profile (name, email, region, budget limit)
  - users/{uid}/transportation/{id}    -> Transportation activities + calculated emissions
  - users/{uid}/food/{id}              -> Food consumption activities + calculated emissions
  - users/{uid}/electricity/{id}       -> Electricity consumption activities + calculated emissions
  - users/{uid}/budget/current         -> Stored monthly carbon budget & usage snapshot
  - users/{uid}/achievements/{badgeId} -> Persisted achievement badge progress & unlock dates
  - users/{uid}/summaries/{YYYY-MM}    -> Stored monthly calculated emission totals
  - users/{uid}/recommendations/{id}   -> Saved AI recommendation sessions

When FIREBASE_CREDENTIALS_PATH or FIREBASE_SERVICE_ACCOUNT_JSON is not yet set,
EcoTrack uses a thread-safe local JSON datastore mirroring the exact same API
so the app stays runnable during initial beginner setup.
"""

import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from config import Config

logger = logging.getLogger(__name__)

# Map API category names to dedicated Firestore subcollection names
CATEGORY_COLLECTIONS = {
    "transport": "transportation",
    "food": "food",
    "electricity": "electricity",
}


def _utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def _category_collection(category):
    col = CATEGORY_COLLECTIONS.get(str(category or "").strip().lower())
    if not col:
        raise ValueError(f"Unsupported emission category: '{category}'")
    return col


def _validate_id(value, label="id"):
    """Reject empty or path-separating document IDs to keep Firestore paths safe."""
    raw = str(value or "").strip()
    if not raw or "/" in raw or "\\" in raw or raw in {".", ".."}:
        raise ValueError(f"Invalid {label}.")
    return raw


def _validate_service_account_dict(data):
    """Ensure a Firebase service account payload contains required fields."""
    required = ("type", "project_id", "private_key", "client_email")
    missing = [field for field in required if not data.get(field)]
    if missing:
        raise ValueError(f"Missing required service account fields: {', '.join(missing)}")
    if data.get("type") != "service_account":
        raise ValueError("Firebase credentials JSON must be of type 'service_account'.")
    return data


class LocalJSONStore:
    """Thread-safe local JSON datastore mirroring the per-user Firestore hierarchy."""

    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write(self._empty_schema())

    @staticmethod
    def _empty_schema():
        return {
            "users": {},
            "transportation": {},
            "food": {},
            "electricity": {},
            "budgets": {},
            "achievements": {},
            "summaries": {},
            "recommendations": {},
        }

    def _read(self):
        try:
            with self.path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            # Ensure older local files upgrade seamlessly
            defaults = self._empty_schema()
            for key, default_val in defaults.items():
                data.setdefault(key, default_val)
            # Migrate legacy flat `emissions` bucket if present
            if "emissions" in data and data["emissions"]:
                for entry_id, entry in data["emissions"].items():
                    cat = entry.get("category")
                    if cat in CATEGORY_COLLECTIONS:
                        col = CATEGORY_COLLECTIONS[cat]
                        data[col].setdefault(entry_id, entry)
                del data["emissions"]
            return data
        except (json.JSONDecodeError, OSError):
            return self._empty_schema()

    def _write(self, data):
        tmp_path = self.path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        tmp_path.replace(self.path)

    # --- Users ---
    def create_user(self, user_data, user_id=None):
        with self.lock:
            db = self._read()
            email = user_data["email"].lower()
            if any(
                u.get("email", "").lower() == email and uid != user_id
                for uid, u in db["users"].items()
            ):
                raise ValueError("An account with this email already exists.")
            uid = user_id or str(uuid.uuid4())
            record = {**user_data, "id": uid, "email": email, "created_at": _utc_now_iso()}
            db["users"][uid] = record
            self._write(db)
            return dict(record)

    def get_user_by_email(self, email):
        with self.lock:
            db = self._read()
            target = (email or "").lower()
            for u in db["users"].values():
                if u.get("email", "").lower() == target:
                    return dict(u)
            return None

    def get_user_by_id(self, user_id):
        with self.lock:
            db = self._read()
            user = db["users"].get(user_id)
            return dict(user) if user else None

    def update_user(self, user_id, updates):
        with self.lock:
            db = self._read()
            if user_id not in db["users"]:
                return None
            db["users"][user_id].update(updates)
            db["users"][user_id]["updated_at"] = _utc_now_iso()
            self._write(db)
            return dict(db["users"][user_id])

    # --- Emissions (stored separately in transportation, food, electricity) ---
    def create_emission(self, emission_data):
        col = _category_collection(emission_data.get("category"))
        with self.lock:
            db = self._read()
            entry_id = str(uuid.uuid4())
            record = {**emission_data, "id": entry_id, "created_at": _utc_now_iso()}
            db[col][entry_id] = record
            self._write(db)
            return dict(record)

    def list_emissions(self, user_id, category=None, start_date=None, end_date=None):
        with self.lock:
            db = self._read()
            collections = [_category_collection(category)] if category else list(CATEGORY_COLLECTIONS.values())
            items = []
            for col in collections:
                items.extend(
                    dict(e) for e in db.get(col, {}).values()
                    if e.get("user_id") == user_id
                )
        if start_date:
            items = [e for e in items if str(e.get("date", "")) >= start_date]
        if end_date:
            items = [e for e in items if str(e.get("date", "")) <= end_date]
        items.sort(key=lambda x: (x.get("date", ""), x.get("created_at", "")), reverse=True)
        return items

    def get_emission(self, user_id, entry_id):
        with self.lock:
            db = self._read()
            for col in CATEGORY_COLLECTIONS.values():
                existing = db.get(col, {}).get(entry_id)
                if existing and existing.get("user_id") == user_id:
                    return dict(existing)
            return None

    def delete_emission(self, user_id, entry_id):
        with self.lock:
            db = self._read()
            for col in CATEGORY_COLLECTIONS.values():
                existing = db.get(col, {}).get(entry_id)
                if existing and existing.get("user_id") == user_id:
                    del db[col][entry_id]
                    self._write(db)
                    return True
            return False

    # --- Carbon Budget ---
    def save_budget(self, user_id, budget_data):
        with self.lock:
            db = self._read()
            record = {**budget_data, "user_id": user_id, "updated_at": _utc_now_iso()}
            db["budgets"][user_id] = record
            self._write(db)
            return dict(record)

    def get_budget(self, user_id):
        with self.lock:
            db = self._read()
            record = db["budgets"].get(user_id)
            return dict(record) if record else None

    # --- Monthly Calculated Summaries ---
    def save_monthly_summary(self, user_id, month_key, summary_data):
        with self.lock:
            db = self._read()
            user_summaries = db["summaries"].setdefault(user_id, {})
            record = {**summary_data, "month": month_key, "user_id": user_id, "updated_at": _utc_now_iso()}
            user_summaries[month_key] = record
            self._write(db)
            return dict(record)

    def get_monthly_summary(self, user_id, month_key):
        with self.lock:
            db = self._read()
            rec = db["summaries"].get(user_id, {}).get(month_key)
            return dict(rec) if rec else None

    def list_monthly_summaries(self, user_id, limit=12):
        with self.lock:
            db = self._read()
            items = [dict(s) for s in db["summaries"].get(user_id, {}).values()]
        items.sort(key=lambda x: x.get("month", ""), reverse=True)
        return items[:limit]

    # --- Achievements ---
    def save_achievements(self, user_id, badges_list):
        with self.lock:
            db = self._read()
            user_badges = db["achievements"].setdefault(user_id, {})
            now = _utc_now_iso()
            stored = []
            for badge in badges_list:
                bid = badge["id"]
                existing = user_badges.get(bid, {})
                earned_at = existing.get("earned_at")
                if badge.get("earned") and not earned_at:
                    earned_at = now
                record = {**badge, "user_id": user_id, "earned_at": earned_at, "updated_at": now}
                user_badges[bid] = record
                stored.append(dict(record))
            self._write(db)
            return stored

    def list_achievements(self, user_id):
        with self.lock:
            db = self._read()
            return [dict(b) for b in db["achievements"].get(user_id, {}).values()]

    # --- AI Recommendations ---
    def save_recommendation(self, rec_data):
        with self.lock:
            db = self._read()
            rec_id = str(uuid.uuid4())
            record = {**rec_data, "id": rec_id, "created_at": _utc_now_iso()}
            db["recommendations"][rec_id] = record
            self._write(db)
            return dict(record)

    def list_recommendations(self, user_id, limit=10):
        with self.lock:
            db = self._read()
            items = [
                dict(r) for r in db["recommendations"].values()
                if r.get("user_id") == user_id
            ]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[:limit]


class FirestoreStore:
    """Google Firebase Firestore repository with strict per-user subcollections."""

    def __init__(self, client):
        self.db = client

    def _user_doc(self, user_id):
        safe_uid = _validate_id(user_id, "user_id")
        return self.db.collection("users").document(safe_uid)

    # --- Users ---
    def create_user(self, user_data, user_id=None):
        email = user_data["email"].lower()
        doc_ref = self._user_doc(user_id) if user_id else self.db.collection("users").document()

        # Check duplicate email when creating without an explicit Firebase Auth UID
        if not user_id:
            existing = self.get_user_by_email(email)
            if existing:
                raise ValueError("An account with this email already exists.")

        record = {**user_data, "id": doc_ref.id, "email": email, "created_at": _utc_now_iso()}
        doc_ref.set(record)
        return record

    def get_user_by_email(self, email):
        target = (email or "").lower()
        users_ref = self.db.collection("users")
        try:
            from google.cloud.firestore_v1.base_query import FieldFilter

            docs = users_ref.where(filter=FieldFilter("email", "==", target)).limit(1).stream()
        except ImportError:
            docs = users_ref.where("email", "==", target).limit(1).stream()
        for doc in docs:
            data = doc.to_dict()
            data["id"] = doc.id
            return data
        return None

    def get_user_by_id(self, user_id):
        doc = self._user_doc(user_id).get()
        if not doc.exists:
            return None
        data = doc.to_dict()
        data["id"] = doc.id
        return data

    def update_user(self, user_id, updates):
        doc_ref = self._user_doc(user_id)
        if not doc_ref.get().exists:
            return None
        doc_ref.update({**updates, "updated_at": _utc_now_iso()})
        return self.get_user_by_id(user_id)

    # --- Emissions (stored under users/{uid}/{transportation|food|electricity}) ---
    def create_emission(self, emission_data):
        user_id = emission_data["user_id"]
        col_name = _category_collection(emission_data.get("category"))
        doc_ref = self._user_doc(user_id).collection(col_name).document()
        record = {**emission_data, "id": doc_ref.id, "created_at": _utc_now_iso()}
        doc_ref.set(record)
        return record

    def list_emissions(self, user_id, category=None, start_date=None, end_date=None):
        collections = [_category_collection(category)] if category else list(CATEGORY_COLLECTIONS.values())
        items = []
        for col_name in collections:
            for doc in self._user_doc(user_id).collection(col_name).stream():
                data = doc.to_dict()
                data["id"] = doc.id
                items.append(data)

        # Filter and sort in Python so no manual composite Firestore index is required
        if start_date:
            items = [e for e in items if str(e.get("date", "")) >= start_date]
        if end_date:
            items = [e for e in items if str(e.get("date", "")) <= end_date]
        items.sort(key=lambda x: (x.get("date", ""), x.get("created_at", "")), reverse=True)
        return items

    def get_emission(self, user_id, entry_id):
        try:
            safe_entry_id = _validate_id(entry_id, "entry_id")
        except ValueError:
            return None
        for col_name in CATEGORY_COLLECTIONS.values():
            doc = self._user_doc(user_id).collection(col_name).document(safe_entry_id).get()
            if doc.exists:
                data = doc.to_dict()
                if data.get("user_id") != user_id:
                    return None
                data["id"] = doc.id
                return data
        return None

    def delete_emission(self, user_id, entry_id):
        try:
            safe_entry_id = _validate_id(entry_id, "entry_id")
        except ValueError:
            return False
        for col_name in CATEGORY_COLLECTIONS.values():
            doc_ref = self._user_doc(user_id).collection(col_name).document(safe_entry_id)
            doc = doc_ref.get()
            if doc.exists:
                if doc.to_dict().get("user_id") != user_id:
                    return False
                doc_ref.delete()
                return True
        return False

    # --- Carbon Budget (users/{uid}/budget/current) ---
    def save_budget(self, user_id, budget_data):
        doc_ref = self._user_doc(user_id).collection("budget").document("current")
        record = {**budget_data, "user_id": user_id, "updated_at": _utc_now_iso()}
        doc_ref.set(record)
        return record

    def get_budget(self, user_id):
        doc = self._user_doc(user_id).collection("budget").document("current").get()
        return doc.to_dict() if doc.exists else None

    # --- Monthly Calculated Summaries (users/{uid}/summaries/{YYYY-MM}) ---
    def save_monthly_summary(self, user_id, month_key, summary_data):
        doc_ref = self._user_doc(user_id).collection("summaries").document(month_key)
        record = {**summary_data, "month": month_key, "user_id": user_id, "updated_at": _utc_now_iso()}
        doc_ref.set(record)
        return record

    def get_monthly_summary(self, user_id, month_key):
        safe_month = _validate_id(month_key, "month_key")
        doc = self._user_doc(user_id).collection("summaries").document(safe_month).get()
        return doc.to_dict() if doc.exists else None

    def list_monthly_summaries(self, user_id, limit=12):
        items = [doc.to_dict() for doc in self._user_doc(user_id).collection("summaries").stream()]
        items.sort(key=lambda x: x.get("month", ""), reverse=True)
        return items[:limit]

    # --- Achievements (users/{uid}/achievements/{badgeId}) ---
    def save_achievements(self, user_id, badges_list):
        col_ref = self._user_doc(user_id).collection("achievements")
        now = _utc_now_iso()
        stored = []
        for badge in badges_list:
            doc_ref = col_ref.document(_validate_id(badge["id"], "badge_id"))
            snap = doc_ref.get()
            existing = snap.to_dict() if snap.exists else {}
            earned_at = existing.get("earned_at")
            if badge.get("earned") and not earned_at:
                earned_at = now
            record = {**badge, "user_id": user_id, "earned_at": earned_at, "updated_at": now}
            doc_ref.set(record)
            stored.append(record)
        return stored

    def list_achievements(self, user_id):
        return [doc.to_dict() for doc in self._user_doc(user_id).collection("achievements").stream()]

    # --- AI Recommendations (users/{uid}/recommendations/{recId}) ---
    def save_recommendation(self, rec_data):
        user_id = rec_data["user_id"]
        doc_ref = self._user_doc(user_id).collection("recommendations").document()
        record = {**rec_data, "id": doc_ref.id, "created_at": _utc_now_iso()}
        doc_ref.set(record)
        return record

    def list_recommendations(self, user_id, limit=10):
        items = []
        for doc in self._user_doc(user_id).collection("recommendations").stream():
            data = doc.to_dict()
            data["id"] = doc.id
            items.append(data)
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[:limit]


class DatabaseManager:
    """Initializes Firebase Admin SDK (Firestore + Auth) or falls back to local JSON."""

    def __init__(self):
        self.mode = "local_json_fallback"
        self.auth_mode = "local_jwt_fallback"
        self.reason = "No Firebase credentials configured; using local JSON storage."
        self.store = None
        self.firebase_auth = None
        self._init_store()

    def _resolve_credentials_path(self, cred_path):
        """Resolve relative credential paths against backend/ as well as CWD."""
        resolved = Path(cred_path)
        if not resolved.is_absolute() and not resolved.exists():
            candidate = Config.BASE_DIR / resolved
            if candidate.exists():
                return candidate
        return resolved

    def _parse_service_account_json(self, raw_json):
        """Parse FIREBASE_SERVICE_ACCOUNT_JSON safely (handles outer quotes & escaped newlines)."""
        cleaned = (raw_json or "").strip()
        if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {"'", '"'}:
            cleaned = cleaned[1:-1].strip()
        data = json.loads(cleaned)
        if isinstance(data, dict) and isinstance(data.get("private_key"), str):
            data["private_key"] = data["private_key"].replace("\\n", "\n")
        return _validate_service_account_dict(data)

    def _init_store(self):
        cred_json = Config.FIREBASE_SERVICE_ACCOUNT_JSON
        cred_path = Config.FIREBASE_CREDENTIALS_PATH or os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()

        # Auto-detect Render's standard Secret File mount when no env var is set
        if not cred_json and not cred_path:
            render_secret_path = Path("/etc/secrets/firebase-service-account.json")
            if render_secret_path.exists():
                cred_path = str(render_secret_path)

        self.credentials_configured = bool(cred_json or cred_path)

        if cred_json or cred_path:
            try:
                import firebase_admin
                from firebase_admin import auth as fb_auth, credentials, firestore

                if cred_json:
                    payload = self._parse_service_account_json(cred_json)
                else:
                    resolved = self._resolve_credentials_path(cred_path)
                    if not resolved.exists():
                        raise FileNotFoundError(f"Firebase credentials file not found: {cred_path}")
                    with resolved.open("r", encoding="utf-8") as fh:
                        payload = _validate_service_account_dict(json.load(fh))

                if not firebase_admin._apps:
                    cred = credentials.Certificate(payload)
                    firebase_admin.initialize_app(cred)

                client = firestore.client()
                self.store = FirestoreStore(client)
                self.firebase_auth = fb_auth
                self.mode = "firestore"
                self.auth_mode = "firebase_auth"
                self.reason = "Connected to Google Firebase Firestore & Firebase Authentication."
                logger.info("EcoTrack initialized with Firebase Admin SDK (Firestore + Auth).")
                return
            except Exception as exc:
                logger.warning("Firebase Admin SDK init failed (%s). Falling back to local JSON.", exc.__class__.__name__)
                self.reason = f"Firebase unavailable ({exc.__class__.__name__}); using local JSON fallback."

        self.store = LocalJSONStore(Config.LOCAL_DB_PATH)
        logger.info("EcoTrack database initialized: Local JSON fallback (%s).", Config.LOCAL_DB_PATH)

    def get_status(self):
        return {
            "mode": self.mode,
            "auth_mode": self.auth_mode,
            "credentials_configured": getattr(self, "credentials_configured", False),
            "detail": self.reason,
        }


# Singleton instances shared across Flask blueprints
db_manager = DatabaseManager()
db = db_manager.store
