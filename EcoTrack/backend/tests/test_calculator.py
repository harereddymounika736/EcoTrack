"""Unit and API tests for EcoTrack's Python carbon calculation engine & routes.

Run from the backend folder using:
    python -m unittest discover -s tests -v
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

# Ensure backend/ modules are importable regardless of where tests are invoked
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.calculator import (
    ValidationError,
    calculate_combined_footprint,
    calculate_electricity,
    calculate_emission,
    calculate_food,
    calculate_total_emissions,
    calculate_transport,
)
from services.database import DatabaseManager, FirestoreStore, LocalJSONStore, _validate_id, _validate_service_account_dict
import services.database as db_module
import app as flask_app_module


class TestTransportCalculations(unittest.TestCase):
    def test_petrol_car_km(self):
        # 20 km * 0.16450 kg CO2e/km (DESNZ 2024) = 3.29 kg
        res = calculate_transport({"mode": "car_petrol", "distance": 20, "distance_unit": "km"})
        self.assertEqual(res["emissions_kg"], 3.29)
        self.assertEqual(res["factor_used"], 0.16450)
        self.assertEqual(res["calculation_method"], "local_documented_factor")

    def test_carpooling_splits_emissions(self):
        # 20 km petrol car split between 2 passengers = 3.29 / 2 = 1.645 kg
        res = calculate_transport({"mode": "car_petrol", "distance": 20, "passengers": 2})
        self.assertEqual(res["emissions_kg"], 1.645)

    def test_miles_converted_to_km(self):
        # 10 mi = 16.09344 km * 0.16450 = 2.647 kg
        res = calculate_transport({"mode": "car_petrol", "distance": 10, "distance_unit": "mi"})
        self.assertAlmostEqual(res["quantity"], 16.09, places=2)
        self.assertAlmostEqual(res["emissions_kg"], 2.647, places=3)

    def test_bus_scales_by_passengers(self):
        # 10 km * 0.10846 * 2 passengers = 2.169 kg
        res = calculate_transport({"mode": "bus", "distance": 10, "passengers": 2})
        self.assertAlmostEqual(res["emissions_kg"], 2.169, places=3)

    def test_zero_tailpipe_modes(self):
        for mode in ("car_electric", "bicycle", "walking"):
            res = calculate_transport({"mode": mode, "distance": 12})
            self.assertEqual(res["emissions_kg"], 0.0)

    def test_rejects_negative_and_zero_distance(self):
        for bad in (-5, -0.01, 0, "abc", None, float("nan"), float("inf")):
            with self.assertRaises(ValidationError):
                calculate_transport({"mode": "car_petrol", "distance": bad})

    def test_rejects_invalid_mode_and_passengers(self):
        with self.assertRaises(ValidationError):
            calculate_transport({"mode": "spaceship", "distance": 10})
        with self.assertRaises(ValidationError):
            calculate_transport({"mode": "car_petrol", "distance": 10, "passengers": 0})
        with self.assertRaises(ValidationError):
            calculate_transport({"mode": "car_petrol", "distance": 10, "passengers": -2})


class TestFoodCalculations(unittest.TestCase):
    def test_chicken_grams(self):
        # 300 g = 0.3 kg * 9.87 kg CO2e/kg = 2.961 kg
        res = calculate_food({"food_type": "chicken", "quantity": 300, "unit": "g"})
        self.assertEqual(res["emissions_kg"], 2.961)
        self.assertEqual(res["quantity"], 0.3)

    def test_rice_kg(self):
        # 0.5 kg * 4.45 = 2.225 kg
        res = calculate_food({"food_type": "rice", "quantity": 0.5, "unit": "kg"})
        self.assertEqual(res["emissions_kg"], 2.225)

    def test_servings_field(self):
        # 2 servings of chicken (100 g standard portion each) = 0.2 kg * 9.87 = 1.974 kg
        res = calculate_food({"food_type": "chicken", "servings": 2})
        self.assertEqual(res["quantity"], 0.2)
        self.assertEqual(res["original_unit"], "servings")
        self.assertEqual(res["emissions_kg"], 1.974)

    def test_servings_via_unit(self):
        # 3 servings of eggs (50 g each) = 0.15 kg * 4.67 = 0.701 kg
        res = calculate_food({"food_type": "eggs", "quantity": 3, "unit": "servings"})
        self.assertEqual(res["quantity"], 0.15)
        self.assertAlmostEqual(res["emissions_kg"], 0.701, places=3)

    def test_rejects_negative_food_inputs(self):
        with self.assertRaises(ValidationError):
            calculate_food({"food_type": "rice", "quantity": -100, "unit": "g"})
        with self.assertRaises(ValidationError):
            calculate_food({"food_type": "rice", "servings": -1})
        with self.assertRaises(ValidationError):
            calculate_food({"food_type": "rice", "servings": 0})
        with self.assertRaises(ValidationError):
            calculate_food({"food_type": "unicorn_steak", "quantity": 100, "unit": "g"})
        with self.assertRaises(ValidationError):
            calculate_food({"food_type": "rice", "quantity": 100, "unit": "liters"})


class TestElectricityCalculations(unittest.TestCase):
    def test_india_grid(self):
        # 15 kWh * 0.727 kg CO2/kWh (CEA v20.0 FY 2023-24) = 10.905 kg
        res = calculate_electricity({"kwh": 15, "region": "IN", "use_live_api": False})
        self.assertEqual(res["emissions_kg"], 10.905)
        self.assertEqual(res["factor_used"], 0.727)

    def test_us_and_uk_grids(self):
        us = calculate_electricity({"kwh": 10, "region": "US", "use_live_api": False})
        gb = calculate_electricity({"kwh": 10, "region": "GB", "use_live_api": False})
        self.assertEqual(us["emissions_kg"], 3.5)
        self.assertEqual(gb["emissions_kg"], 2.071)

    def test_rejects_negative_and_invalid_electricity(self):
        for bad in (-10, 0, "xyz", None):
            with self.assertRaises(ValidationError):
                calculate_electricity({"kwh": bad, "region": "IN"})
        with self.assertRaises(ValidationError):
            calculate_electricity({"kwh": 10, "region": "ZZ"})


class TestTotalAndCombinedCalculations(unittest.TestCase):
    def test_total_adds_all_three_categories(self):
        res = calculate_total_emissions(3.29, 2.961, 10.905)
        self.assertEqual(res["total_kg"], 17.156)

    def test_total_rejects_negative_category(self):
        with self.assertRaises(ValidationError):
            calculate_total_emissions(-1.0, 2.0, 3.0)

    def test_combined_footprint_dispatch(self):
        res = calculate_emission("combined", {
            "transport": {"mode": "car_petrol", "distance": 20},
            "food": {"food_type": "chicken", "servings": 2},
            "electricity": {"kwh": 10, "region": "IN", "use_live_api": False},
        })
        self.assertAlmostEqual(res["transport_kg"], 3.29, places=3)
        self.assertAlmostEqual(res["food_kg"], 1.974, places=3)
        self.assertAlmostEqual(res["electricity_kg"], 7.27, places=3)
        self.assertAlmostEqual(res["total_kg"], 12.534, places=3)

    def test_combined_requires_at_least_one_category(self):
        with self.assertRaises(ValidationError):
            calculate_combined_footprint({})


class TestFlaskAPIEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        temp_store = LocalJSONStore(os.path.join(self.tmpdir.name, "test_db.json"))

        # Swap singleton store in route and service modules so real local DB is never modified
        self._orig_stores = {}
        for mod_name in (
            "middleware.auth",
            "routes.auth_routes",
            "routes.emission_routes",
            "routes.budget_routes",
            "routes.analytics_routes",
            "routes.ai_routes",
            "services.sync_service",
        ):
            mod = sys.modules[mod_name]
            self._orig_stores[mod_name] = mod.db
            mod.db = temp_store

        self._orig_auth_mode = db_module.db_manager.auth_mode
        self._orig_fb_auth = db_module.db_manager.firebase_auth
        db_module.db_manager.auth_mode = "local_jwt_fallback"
        db_module.db_manager.firebase_auth = None

        self.client = flask_app_module.app.test_client()

    def tearDown(self):
        for mod_name, orig in self._orig_stores.items():
            sys.modules[mod_name].db = orig
        db_module.db_manager.auth_mode = self._orig_auth_mode
        db_module.db_manager.firebase_auth = self._orig_fb_auth
        self.tmpdir.cleanup()

    def _register_and_headers(self):
        resp = self.client.post("/api/auth/register", json={
            "name": "Test User",
            "email": "unittest@ecotrack.test",
            "password": "Password123",
            "monthly_budget_kg": 200,
            "electricity_region": "IN",
        })
        self.assertEqual(resp.status_code, 201)
        token = resp.get_json()["token"]
        return {"Authorization": f"Bearer {token}"}

    def test_full_api_workflow(self):
        headers = self._register_and_headers()

        # 1. Dedicated category endpoints
        r_t = self.client.post("/api/emissions/transport", headers=headers, json={
            "mode": "car_petrol", "distance": 20, "distance_unit": "km",
        })
        self.assertEqual(r_t.status_code, 201)
        self.assertEqual(r_t.get_json()["entry"]["emissions_kg"], 3.29)

        r_f = self.client.post("/api/emissions/food", headers=headers, json={
            "food_type": "chicken", "servings": 2,
        })
        self.assertEqual(r_f.status_code, 201)
        self.assertEqual(r_f.get_json()["entry"]["emissions_kg"], 1.974)

        r_e = self.client.post("/api/emissions/electricity", headers=headers, json={
            "kwh": 10, "region": "IN",
        })
        self.assertEqual(r_e.status_code, 201)
        self.assertEqual(r_e.get_json()["entry"]["emissions_kg"], 7.27)

        # 2. Invalid negative input must return 400 JSON error
        bad = self.client.post("/api/emissions/transport", headers=headers, json={
            "mode": "car_petrol", "distance": -5,
        })
        self.assertEqual(bad.status_code, 400)
        self.assertIn("error", bad.get_json())

        # 3. Totals endpoint adds all 3 categories
        totals = self.client.get("/api/emissions/totals", headers=headers)
        self.assertEqual(totals.status_code, 200)
        self.assertAlmostEqual(totals.get_json()["total_kg"], 12.534, places=3)

        # 4. Carbon budget GET & PUT
        b_put = self.client.put("/api/budget", headers=headers, json={"monthly_budget_kg": 100})
        self.assertEqual(b_put.status_code, 200)
        self.assertEqual(b_put.get_json()["budget"]["limit_kg"], 100.0)

        b_bad = self.client.put("/api/budget", headers=headers, json={"monthly_budget_kg": -50})
        self.assertEqual(b_bad.status_code, 400)

        # 5. History, Achievements, AI recommendations
        hist = self.client.get("/api/analytics/history?period=monthly", headers=headers)
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(len(hist.get_json()["series"]), 6)

        badges = self.client.get("/api/analytics/badges", headers=headers)
        self.assertEqual(badges.status_code, 200)
        self.assertGreaterEqual(badges.get_json()["earned_count"], 2)

        ai = self.client.post("/api/ai/recommendations", headers=headers, json={"question": "Tips?"})
        self.assertEqual(ai.status_code, 201)
        self.assertIsInstance(ai.get_json()["recommendation"]["recommendations"], list)

        # 6. Stored monthly summaries endpoint
        summaries = self.client.get("/api/emissions/summaries", headers=headers)
        self.assertEqual(summaries.status_code, 200)
        self.assertGreaterEqual(summaries.get_json()["count"], 1)

    def test_user_data_isolation(self):
        headers_a = self._register_and_headers()
        reg_b = self.client.post("/api/auth/register", json={
            "name": "User B",
            "email": "userb@ecotrack.test",
            "password": "Password123",
            "monthly_budget_kg": 300,
            "electricity_region": "US",
        })
        self.assertEqual(reg_b.status_code, 201)
        headers_b = {"Authorization": f"Bearer {reg_b.get_json()['token']}"}

        created = self.client.post("/api/emissions/transport", headers=headers_a, json={
            "mode": "car_petrol", "distance": 10, "date": "2026-10-15",
        })
        entry_id = created.get_json()["entry"]["id"]

        # User B must not see or delete User A's entry
        list_b = self.client.get("/api/emissions", headers=headers_b)
        self.assertEqual(list_b.get_json()["count"], 0)
        del_b = self.client.delete(f"/api/emissions/{entry_id}", headers=headers_b)
        self.assertEqual(del_b.status_code, 404)

        # User A deleting past-month entry updates that month's stored summary
        del_a = self.client.delete(f"/api/emissions/{entry_id}", headers=headers_a)
        self.assertEqual(del_a.status_code, 200)
        sums_a = self.client.get("/api/emissions/summaries", headers=headers_a).get_json()["summaries"]
        oct_sum = next((s for s in sums_a if s.get("month") == "2026-10"), None)
        self.assertIsNotNone(oct_sum)
        self.assertEqual(oct_sum["total_kg"], 0.0)

    def test_firebase_auth_id_token_verification_and_sync(self):
        class ExpiredIdTokenError(Exception):
            pass

        class FakeFirebaseAuth:
            def __init__(self):
                self.deleted_uids = []

            def verify_id_token(self, token):
                if token == "valid-fb-token":
                    return {"uid": "fb_uid_123", "email": "fbuser@ecotrack.test", "name": "FB User"}
                if token == "expired-fb-token":
                    raise ExpiredIdTokenError("expired")
                raise ValueError("bad token")

            def create_user(self, email, password, display_name):
                class _User:
                    uid = "fb_created_uid"
                return _User()

            def delete_user(self, uid):
                self.deleted_uids.append(uid)

        db_module.db_manager.auth_mode = "firebase_auth"
        db_module.db_manager.firebase_auth = FakeFirebaseAuth()

        # Missing / invalid / expired tokens must return 401
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertEqual(
            self.client.get("/api/auth/me", headers={"Authorization": "Bearer expired-fb-token"}).status_code,
            401,
        )
        expired_msg = self.client.get(
            "/api/auth/me", headers={"Authorization": "Bearer expired-fb-token"}
        ).get_json()["error"]
        self.assertIn("expired", expired_msg.lower())

        # Local /login must explain Firebase Auth is active
        login_resp = self.client.post("/api/auth/login", json={"email": "a@b.com", "password": "secret"})
        self.assertEqual(login_resp.status_code, 400)
        self.assertIn("Firebase", login_resp.get_json()["error"])

        # Valid Firebase ID token auto-creates users/{uid} profile
        fb_headers = {"Authorization": "Bearer valid-fb-token"}
        me_resp = self.client.get("/api/auth/me", headers=fb_headers)
        self.assertEqual(me_resp.status_code, 200)
        user = me_resp.get_json()["user"]
        self.assertEqual(user["id"], "fb_uid_123")
        self.assertEqual(user["auth_provider"], "firebase")

        # /api/auth/sync validates invalid fields
        bad_sync = self.client.post("/api/auth/sync", headers=fb_headers, json={"monthly_budget_kg": -10})
        self.assertEqual(bad_sync.status_code, 400)

        # /api/auth/sync persists valid profile fields
        sync_resp = self.client.post("/api/auth/sync", headers=fb_headers, json={
            "name": "Verified FB User",
            "electricity_region": "GB",
            "monthly_budget_kg": 180,
        })
        self.assertEqual(sync_resp.status_code, 200)
        self.assertEqual(sync_resp.get_json()["user"]["electricity_region"], "GB")
        self.assertEqual(sync_resp.get_json()["user"]["monthly_budget_kg"], 180.0)

    def test_rs256_token_mismatch_returns_clear_401(self):
        import base64
        import json

        # Build a syntactically shaped RS256 JWT (never trusted or verified!)
        hdr = base64.urlsafe_b64encode(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        body = base64.urlsafe_b64encode(json.dumps({"sub": "uid_x"}).encode()).rstrip(b"=").decode()
        fake_rs256 = f"{hdr}.{body}.fakesig"

        db_module.db_manager.auth_mode = "local_jwt_fallback"
        db_module.db_manager.firebase_auth = None
        resp = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {fake_rs256}"})
        self.assertEqual(resp.status_code, 401)
        self.assertIn("mismatch", resp.get_json()["error"].lower())

    def test_service_account_json_parser_handles_quotes_and_escaped_newlines(self):
        import json

        mgr = DatabaseManager.__new__(DatabaseManager)
        raw = "'" + json.dumps({
            "type": "service_account",
            "project_id": "demo-project",
            "private_key": "line1\\nline2",
            "client_email": "test@demo.iam.gserviceaccount.com",
        }) + "'"
        parsed = mgr._parse_service_account_json(raw)
        self.assertEqual(parsed["private_key"], "line1\nline2")


class _FakeDocSnapshot:
    def __init__(self, doc_id, data):
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self):
        return dict(self._data) if self._data is not None else None


class _FakeDocRef:
    def __init__(self, store, path):
        self._store = store
        self._path = path
        self.id = path.split("/")[-1]

    def set(self, data):
        self._store[self._path] = dict(data)

    def update(self, data):
        if self._path in self._store:
            self._store[self._path].update(data)

    def get(self):
        return _FakeDocSnapshot(self.id, self._store.get(self._path))

    def delete(self):
        self._store.pop(self._path, None)

    def collection(self, name):
        return _FakeCollectionRef(self._store, f"{self._path}/{name}")


class _FakeCollectionRef:
    def __init__(self, store, prefix):
        self._store = store
        self._prefix = prefix
        self._counter = 0

    def document(self, doc_id=None):
        if doc_id is None:
            self._store["__seq__"] = self._store.get("__seq__", 0) + 1
            doc_id = f"doc_{self._store['__seq__']}"
        return _FakeDocRef(self._store, f"{self._prefix}/{doc_id}")

    def stream(self):
        prefix = f"{self._prefix}/"
        for k, v in list(self._store.items()):
            if k == "__seq__":
                continue
            if k.startswith(prefix) and "/" not in k[len(prefix):]:
                yield _FakeDocSnapshot(k[len(prefix):], v)


class _FakeFirestoreClient:
    def __init__(self):
        self.data = {}

    def collection(self, name):
        return _FakeCollectionRef(self.data, name)


class TestFirestoreStoreStructure(unittest.TestCase):
    def test_per_user_subcollection_paths_and_isolation(self):
        client = _FakeFirestoreClient()
        store = FirestoreStore(client)

        store.create_user({"name": "Alice", "email": "alice@test.com", "monthly_budget_kg": 250}, user_id="uid_alice")
        store.create_user({"name": "Bob", "email": "bob@test.com", "monthly_budget_kg": 250}, user_id="uid_bob")

        t_entry = store.create_emission({"user_id": "uid_alice", "category": "transport", "emissions_kg": 3.29, "date": "2026-12-01"})
        f_entry = store.create_emission({"user_id": "uid_alice", "category": "food", "emissions_kg": 2.5, "date": "2026-12-01"})
        e_entry = store.create_emission({"user_id": "uid_alice", "category": "electricity", "emissions_kg": 7.27, "date": "2026-12-01"})
        store.save_budget("uid_alice", {"limit_kg": 250, "used_kg": 13.06})
        store.save_monthly_summary("uid_alice", "2026-12", {"total_kg": 13.06})
        store.save_achievements("uid_alice", [{"id": "first_log", "earned": True}])
        rec = store.save_recommendation({"user_id": "uid_alice", "recommendations": []})

        self.assertIn("users/uid_alice", client.data)
        self.assertIn(f"users/uid_alice/transportation/{t_entry['id']}", client.data)
        self.assertIn(f"users/uid_alice/food/{f_entry['id']}", client.data)
        self.assertIn(f"users/uid_alice/electricity/{e_entry['id']}", client.data)
        self.assertIn("users/uid_alice/budget/current", client.data)
        self.assertIn("users/uid_alice/summaries/2026-12", client.data)
        self.assertIn("users/uid_alice/achievements/first_log", client.data)
        self.assertIn(f"users/uid_alice/recommendations/{rec['id']}", client.data)

        # Bob cannot access or delete Alice's records
        self.assertEqual(store.list_emissions("uid_bob"), [])
        self.assertIsNone(store.get_emission("uid_bob", t_entry["id"]))
        self.assertFalse(store.delete_emission("uid_bob", t_entry["id"]))

        # Path traversal IDs are rejected
        with self.assertRaises(ValueError):
            _validate_id("uid_alice/other")
        with self.assertRaises(ValueError):
            _validate_service_account_dict({"type": "authorized_user"})

    def test_database_manager_relative_path_and_safe_fallback(self):
        mgr = DatabaseManager()
        status = mgr.get_status()
        self.assertIn(status["mode"], {"firestore", "local_json_fallback"})
        self.assertIn("credentials_configured", status)
        resolved = mgr._resolve_credentials_path("config.py")
        self.assertTrue(resolved.exists())


class TestGroqAIRecommendations(unittest.TestCase):
    def test_summary_includes_real_categories_and_trends_without_inventing(self):
        from datetime import date
        from services.ai_recommendations import _summarize_user_emissions

        ref = date(2026, 12, 22)
        entries = [
            # Current 30-day window
            {"category": "transport", "subcategory": "car_petrol", "label": "Petrol Car", "quantity": 20, "unit": "km", "emissions_kg": 3.29, "date": "2026-12-20"},
            {"category": "food", "subcategory": "chicken", "label": "Chicken", "quantity": 0.2, "unit": "kg", "emissions_kg": 1.97, "date": "2026-12-19"},
            {"category": "electricity", "subcategory": "grid_in", "label": "India Grid", "quantity": 10, "unit": "kWh", "emissions_kg": 7.27, "date": "2026-12-18"},
            # Previous 30-day window
            {"category": "transport", "subcategory": "car_petrol", "label": "Petrol Car", "quantity": 40, "unit": "km", "emissions_kg": 10.0, "date": "2026-11-10"},
        ]
        profile = _summarize_user_emissions(entries, 250.0, "IN", reference_date=ref)
        self.assertEqual(profile["by_category"]["transport"], 3.29)
        self.assertEqual(profile["by_category"]["food"], 1.97)
        self.assertEqual(profile["by_category"]["electricity"], 7.27)
        self.assertEqual(profile["total_kg"], 12.53)
        self.assertEqual(profile["trends"]["direction"], "increasing")
        self.assertEqual(profile["trends"]["previous_30_days"]["total_kg"], 10.0)
        self.assertEqual(profile["trends"]["change_kg"], 2.53)
        self.assertEqual(profile["trends"]["change_percent"], 25.3)

        # Empty entries must NOT invent trends
        empty_profile = _summarize_user_emissions([], 250.0, "IN", reference_date=ref)
        self.assertEqual(empty_profile["total_kg"], 0.0)
        self.assertEqual(empty_profile["entry_count"], 0)
        self.assertEqual(empty_profile["trends"]["direction"], "insufficient_data")
        self.assertIsNone(empty_profile["trends"]["change_kg"])

    def test_fallback_when_api_key_missing(self):
        from services import ai_recommendations
        from config import Config

        orig_key = Config.GROQ_API_KEY
        try:
            Config.GROQ_API_KEY = ""
            res = ai_recommendations.generate_recommendations([], monthly_budget_kg=250, electricity_region="IN")
            self.assertTrue(res["is_fallback"])
            self.assertEqual(res["provider"], "rule_based_fallback")
            self.assertGreaterEqual(len(res["recommendations"]), 3)
            self.assertLessEqual(len(res["recommendations"]), 5)
            self.assertIn("not guaranteed", res["disclaimer"].lower())
            self.assertIn("fallback", res["notice"].lower())
            for rec in res["recommendations"]:
                self.assertTrue(rec.get("why_it_matters"))
                self.assertIn(rec["category"], {"transport", "food", "electricity", "general"})
        finally:
            Config.GROQ_API_KEY = orig_key

    def test_groq_sdk_success_and_error_handling(self):
        import json
        import types
        from unittest.mock import patch
        from services import ai_recommendations
        from config import Config

        sample_entries = [
            {"category": "transport", "subcategory": "car_petrol", "label": "Petrol Car", "quantity": 25, "unit": "km", "emissions_kg": 4.11, "date": "2026-12-20"},
            {"category": "food", "subcategory": "rice", "label": "Rice", "quantity": 0.5, "unit": "kg", "emissions_kg": 2.23, "date": "2026-12-19"},
            {"category": "electricity", "subcategory": "grid_in", "label": "India Grid", "quantity": 12, "unit": "kWh", "emissions_kg": 8.72, "date": "2026-12-18"},
        ]

        captured = {}

        class _Msg:
            content = json.dumps({
                "summary": "Your logged total is 15.1 kg CO2e, led by household electricity.",
                "recommendations": [
                    {
                        "title": "Trim AC standby hours",
                        "category": "electricity",
                        "impact_level": "High",
                        "why_it_matters": "Electricity is your largest logged source at 8.72 kg CO2e.",
                        "estimated_reduction_kg": 1.3,
                        "action_steps": ["Raise cooling setpoint by 1 degree", "Turn off idle power strips"],
                    },
                    {
                        "title": "Shift one petrol car trip to rail",
                        "category": "transport",
                        "impact_level": "Medium",
                        "why_it_matters": "Transport adds 4.11 kg CO2e from fossil-fuel driving.",
                        "estimated_reduction_kg": 1.0,
                        "action_steps": ["Try metro or bus once this week"],
                    },
                    {
                        "title": "Prevent cooked rice waste",
                        "category": "food",
                        "impact_level": "Low",
                        "why_it_matters": "Food totals 2.23 kg CO2e; avoiding waste keeps lifecycle impact down.",
                        "estimated_reduction_kg": 0.3,
                        "action_steps": ["Measure portions before cooking"],
                    },
                ],
            })

        class _Choice:
            message = _Msg()

        class _Completion:
            choices = [_Choice()]

        class _FakeGroq:
            def __init__(self, api_key, timeout=20.0, max_retries=1):
                captured["api_key"] = api_key
                self.chat = types.SimpleNamespace(
                    completions=types.SimpleNamespace(create=self._create)
                )

            def _create(self, **kwargs):
                captured["kwargs"] = kwargs
                return _Completion()

        class RateLimitError(Exception):
            pass

        class _FailingGroq:
            def __init__(self, api_key, timeout=20.0, max_retries=1):
                self.chat = types.SimpleNamespace(
                    completions=types.SimpleNamespace(create=self._create)
                )

            def _create(self, **kwargs):
                raise RateLimitError("secret-debug-info-should-not-leak")

        orig_key = Config.GROQ_API_KEY
        try:
            Config.GROQ_API_KEY = "test-groq-key-not-real"
            fake_mod = types.SimpleNamespace(Groq=_FakeGroq)
            with patch.dict(sys.modules, {"groq": fake_mod}):
                res = ai_recommendations.generate_recommendations(sample_entries, 250.0, "IN")
            self.assertEqual(res["provider"], "groq_ai")
            self.assertFalse(res["is_fallback"])
            self.assertEqual(captured["api_key"], "test-groq-key-not-real")
            prompt_text = captured["kwargs"]["messages"][1]["content"]
            self.assertIn('"transport": 4.11', prompt_text)
            self.assertIn('"food": 2.23', prompt_text)
            self.assertIn('"electricity": 8.72', prompt_text)
            self.assertIn('"trends"', prompt_text)
            self.assertEqual(len(res["recommendations"]), 3)
            self.assertIn("not guaranteed", res["disclaimer"].lower())

            # Error path returns friendly message and does not leak raw error text
            fail_mod = types.SimpleNamespace(Groq=_FailingGroq)
            with patch.dict(sys.modules, {"groq": fail_mod}):
                err_res = ai_recommendations.generate_recommendations(sample_entries, 250.0, "IN")
            self.assertTrue(err_res["is_fallback"])
            self.assertEqual(err_res["provider"], "rule_based_fallback")
            self.assertIn("temporarily busy", err_res["notice"].lower())
            self.assertNotIn("secret-debug-info", err_res["notice"])
        finally:
            Config.GROQ_API_KEY = orig_key


class TestCarbonInterfaceIntegration(unittest.TestCase):
    def test_unsupported_region_and_food_skip_api(self):
        from unittest.mock import patch
        from services import carbon_interface
        from config import Config

        orig_key = Config.CARBON_INTERFACE_API_KEY
        try:
            Config.CARBON_INTERFACE_API_KEY = "ci-test-key"
            with patch("services.carbon_interface.requests.post") as mock_post:
                el = calculate_electricity({"kwh": 10, "region": "IN", "use_live_api": True})
                food = calculate_food({"food_type": "rice", "quantity": 1, "unit": "kg"})
                mock_post.assert_not_called()
            self.assertEqual(el["calculation_method"], "local_documented_factor")
            self.assertEqual(food["calculation_method"], "local_documented_factor")
            self.assertIsNone(el["api_provider"])
        finally:
            Config.CARBON_INTERFACE_API_KEY = orig_key

    def test_electricity_flight_vehicle_success_payloads(self):
        from unittest.mock import MagicMock, patch
        from config import Config

        def _fake_resp(status, payload):
            r = MagicMock()
            r.status_code = status
            r.headers = {}
            r.json.return_value = payload
            return r

        orig_key = Config.CARBON_INTERFACE_API_KEY
        try:
            Config.CARBON_INTERFACE_API_KEY = "ci-secret-key"

            # Electricity US-CA
            with patch("services.carbon_interface.requests.post") as mock_post:
                mock_post.return_value = _fake_resp(201, {
                    "data": {
                        "id": "est_elec_1",
                        "attributes": {
                            "carbon_kg": 4.25,
                            "carbon_g": 4250,
                            "carbon_lb": 9.37,
                            "carbon_mt": 0.00425,
                            "estimated_at": "2026-12-22T18:00:00Z",
                        },
                    }
                })
                res = calculate_electricity({"kwh": 10, "region": "US", "state": "CA", "use_live_api": True})
                sent = mock_post.call_args.kwargs["json"]
                self.assertEqual(sent, {"type": "electricity", "electricity_unit": "kwh", "electricity_value": 10.0, "country": "us", "state": "ca"})
                self.assertEqual(res["calculation_method"], "carbon_interface_api")
                self.assertEqual(res["api_provider"], "carbon_interface")
                self.assertEqual(res["external_estimate_id"], "est_elec_1")
                self.assertEqual(res["emissions_kg"], 4.25)
                self.assertFalse(res["fallback_used"])

            # Flight DEL -> BOM
            with patch("services.carbon_interface.requests.post") as mock_post:
                mock_post.return_value = _fake_resp(201, {
                    "data": {
                        "id": "est_flight_1",
                        "attributes": {"carbon_kg": 112.4, "estimated_at": "2026-12-22T18:01:00Z"},
                    }
                })
                res = calculate_transport({
                    "mode": "flight_domestic",
                    "distance": 1148,
                    "departure_airport": "del",
                    "destination_airport": "bom",
                    "passengers": 2,
                    "cabin_class": "economy",
                })
                sent = mock_post.call_args.kwargs["json"]
                self.assertEqual(sent["type"], "flight")
                self.assertEqual(sent["legs"], [{"departure_airport": "DEL", "destination_airport": "BOM"}])
                self.assertEqual(sent["passengers"], 2)
                self.assertEqual(res["external_estimate_id"], "est_flight_1")
                self.assertEqual(res["emissions_kg"], 112.4)

            # Vehicle model with carpool split
            with patch("services.carbon_interface.requests.post") as mock_post:
                mock_post.return_value = _fake_resp(201, {
                    "data": {
                        "id": "est_veh_1",
                        "attributes": {"carbon_kg": 6.0, "estimated_at": "2026-12-22T18:02:00Z"},
                    }
                })
                res = calculate_transport({
                    "mode": "car_petrol",
                    "distance": 20,
                    "passengers": 2,
                    "vehicle_model_id": "7268a9b7-17e8-4c8d-a9b1-1234567890ab",
                })
                self.assertEqual(res["calculation_method"], "carbon_interface_api")
                self.assertEqual(res["emissions_kg"], 3.0)
                self.assertEqual(res["external_estimate_id"], "est_veh_1")
        finally:
            Config.CARBON_INTERFACE_API_KEY = orig_key

    def test_error_rate_limit_and_secret_scrubbing(self):
        from unittest.mock import MagicMock, patch
        from services import carbon_interface
        from config import Config

        orig_key = Config.CARBON_INTERFACE_API_KEY
        try:
            Config.CARBON_INTERFACE_API_KEY = "ci-ultra-secret-key"

            # Rate limit (HTTP 429) falls back cleanly to local calculation
            r429 = MagicMock()
            r429.status_code = 429
            r429.headers = {"Retry-After": "60"}
            r429.json.return_value = {"message": "Rate limit exceeded"}
            with patch("services.carbon_interface.requests.post", return_value=r429):
                res = calculate_electricity({"kwh": 10, "region": "US", "use_live_api": True})
            self.assertEqual(res["calculation_method"], "local_documented_factor")
            self.assertTrue(res["fallback_used"])
            self.assertIn("429", res["fallback_reason"])
            self.assertIn("60s", res["fallback_reason"])

            # Unconfirmed email (HTTP 401) maps clearly without leaking API key
            r401 = MagicMock()
            r401.status_code = 401
            r401.headers = {}
            r401.json.return_value = {"message": "Your email has not been confirmed. ci-ultra-secret-key"}
            with patch("services.carbon_interface.requests.post", return_value=r401):
                data, err = carbon_interface.estimate_electricity(10, "us")
            self.assertIsNone(data)
            self.assertIn("not yet confirmed", err.lower())
            self.assertNotIn("ci-ultra-secret-key", err)
            self.assertNotIn("ci-ultra-secret-key", carbon_interface._sanitize("err ci-ultra-secret-key"))
        finally:
            Config.CARBON_INTERFACE_API_KEY = orig_key


class TestBudgetAndAchievements(unittest.TestCase):
    def test_daily_and_monthly_budget_statuses(self):
        from datetime import date
        from services.sync_service import compute_budget_snapshot

        ref = date(2026, 12, 22)
        entries = [
            {"category": "transport", "emissions_kg": 9.0, "date": "2026-12-22"},
            {"category": "electricity", "emissions_kg": 40.0, "date": "2026-12-10"},
        ]
        # Daily budget 8.0 kg -> 9.0 used today -> exceeded (-1.0 remaining)
        daily_snap = compute_budget_snapshot(
            entries,
            {"budget_period": "daily", "daily_budget_kg": 8.0, "monthly_budget_kg": 250.0},
            reference_date=ref,
        )
        self.assertEqual(daily_snap["period"], "daily")
        self.assertEqual(daily_snap["used_kg"], 9.0)
        self.assertEqual(daily_snap["remaining_kg"], -1.0)
        self.assertEqual(daily_snap["status"], "exceeded")
        self.assertEqual(daily_snap["monthly"]["used_kg"], 49.0)
        self.assertEqual(daily_snap["monthly"]["status"], "on_track")

        # Warning state at 80%..100%
        warn_snap = compute_budget_snapshot(
            entries,
            {"budget_period": "daily", "daily_budget_kg": 10.0, "monthly_budget_kg": 55.0},
            reference_date=ref,
        )
        self.assertEqual(warn_snap["status"], "warning")
        self.assertEqual(warn_snap["monthly"]["status"], "warning")

    def test_all_achievement_conditions(self):
        from datetime import date
        from services.badges import evaluate_badges

        ref = date(2026, 12, 22)

        def _by_id(result):
            return {b["id"]: b for b in result["badges"]}

        # Empty -> 0 badges unlocked
        empty = _by_id(evaluate_badges([], monthly_budget_kg=100.0, reference_date=ref))
        self.assertFalse(any(b["earned"] for b in empty.values()))

        # Energy Saver stays locked when 3 logs average > 15 kWh
        high_energy = [
            {"category": "electricity", "subcategory": "IN", "quantity": 20.0, "emissions_kg": 14.54, "date": "2026-12-20"},
            {"category": "electricity", "subcategory": "IN", "quantity": 18.0, "emissions_kg": 13.09, "date": "2026-12-21"},
            {"category": "electricity", "subcategory": "IN", "quantity": 22.0, "emissions_kg": 15.99, "date": "2026-12-22"},
        ]
        res_high = _by_id(evaluate_badges(high_energy, monthly_budget_kg=100.0, reference_date=ref))
        self.assertTrue(res_high["green_beginner"]["earned"])
        self.assertFalse(res_high["energy_saver"]["earned"])
        self.assertIn("20.0 kWh", res_high["energy_saver"]["note"])
        self.assertTrue(res_high["consistency_champion"]["earned"])

        # Unlock ALL 8 badges with real qualifying records
        qualifying = [
            # 3 electricity logs averaging 10 kWh -> Energy Saver
            {"category": "electricity", "subcategory": "IN", "quantity": 10.0, "emissions_kg": 7.27, "date": "2026-12-18"},
            {"category": "electricity", "subcategory": "IN", "quantity": 10.0, "emissions_kg": 7.27, "date": "2026-12-19"},
            {"category": "electricity", "subcategory": "IN", "quantity": 10.0, "emissions_kg": 7.27, "date": "2026-12-20"},
            # 3 green transport trips -> Sustainable Traveller
            {"category": "transport", "subcategory": "bicycle", "quantity": 5.0, "emissions_kg": 0.0, "date": "2026-12-20"},
            {"category": "transport", "subcategory": "metro", "quantity": 8.0, "emissions_kg": 0.22, "date": "2026-12-21"},
            {"category": "transport", "subcategory": "walking", "quantity": 2.0, "emissions_kg": 0.0, "date": "2026-12-22"},
            # 5 plant-based foods -> Plant-Forward Eater (total = 11 logs >= 10 -> Consistent Tracker)
            {"category": "food", "subcategory": "tofu", "quantity": 0.2, "emissions_kg": 0.6, "date": "2026-12-18"},
            {"category": "food", "subcategory": "pulses", "quantity": 0.2, "emissions_kg": 0.2, "date": "2026-12-19"},
            {"category": "food", "subcategory": "peas", "quantity": 0.2, "emissions_kg": 0.2, "date": "2026-12-20"},
            {"category": "food", "subcategory": "apples", "quantity": 0.2, "emissions_kg": 0.1, "date": "2026-12-21"},
            {"category": "food", "subcategory": "bananas", "quantity": 0.2, "emissions_kg": 0.2, "date": "2026-12-22"},
        ]
        all_earned = _by_id(evaluate_badges(qualifying, monthly_budget_kg=100.0, reference_date=ref))
        for bid in (
            "green_beginner",
            "energy_saver",
            "sustainable_traveller",
            "eco_warrior",
            "consistency_champion",
            "full_spectrum",
            "plant_forward",
            "consistent_tracker",
        ):
            self.assertTrue(all_earned[bid]["earned"], f"Expected {bid} to be earned")

        # Over budget locks Eco Warrior with explanatory note
        over_budget = _by_id(evaluate_badges(qualifying, monthly_budget_kg=10.0, reference_date=ref))
        self.assertFalse(over_budget["eco_warrior"]["earned"])
        self.assertIn("over monthly budget", over_budget["eco_warrior"]["note"].lower())

    def test_firestore_achievement_persistence_preserves_earned_at(self):
        client = _FakeFirestoreClient()
        store = FirestoreStore(client)
        first = store.save_achievements("uid_test", [{"id": "green_beginner", "earned": True}])
        earned_at_1 = first[0]["earned_at"]
        self.assertIsNotNone(earned_at_1)
        second = store.save_achievements("uid_test", [{"id": "green_beginner", "earned": True}])
        self.assertEqual(second[0]["earned_at"], earned_at_1)
        self.assertIn("users/uid_test/achievements/green_beginner", client.data)


if __name__ == "__main__":
    unittest.main()
