"""Optional Carbon Interface API v1 client with safe error, rate-limit, and fallback handling.

Official documentation: https://docs.carboninterface.com/
Base URL: https://www.carboninterface.com/api/v1
Authentication: Authorization: Bearer <CARBON_INTERFACE_API_KEY>

Supported Carbon Interface API v1 estimate types relevant to EcoTrack:
  - electricity: US, CA, GB, and EU countries (ISO 3166-1 alpha-2). India (IN) is NOT supported.
  - flight: Passenger air travel using 3-letter IATA airport codes and cabin class.
  - vehicle: Specific vehicle models using a `vehicle_model_id` from /vehicle_makes & /vehicle_models.

NOT supported by Carbon Interface API v1 (always use EcoTrack's local Python engine):
  - food consumption
  - motorcycles, local buses, trains, metro, bicycles, walking
  - India (IN) grid electricity

When CARBON_INTERFACE_API_KEY is missing, unconfirmed, rate-limited (HTTP 429),
invalid, or the activity/region is unsupported, callers fall back cleanly to
EcoTrack's documented local emission calculation engine. API keys are read
strictly from backend environment variables and are never logged or exposed.
"""

import logging
import time
import requests
from config import Config

logger = logging.getLogger(__name__)

API_BASE_URL = "https://www.carboninterface.com/api/v1"

SUPPORTED_ELECTRICITY_COUNTRIES = {
    "us", "ca", "at", "be", "bg", "hr", "cy", "cz", "dk", "ee",
    "fi", "fr", "de", "gr", "hu", "ie", "it", "lv", "lt", "lu",
    "mt", "nl", "pl", "pt", "ro", "sk", "si", "es", "se", "gb",
}

SUPPORTED_CABIN_CLASSES = {"economy", "premium", "business", "first"}

# Simple in-memory cache for read-only vehicle catalog lookups to conserve API quota
_catalog_cache = {}
_CACHE_TTL_SECONDS = 3600


def is_configured():
    """Return True if a Carbon Interface API key is set in backend/.env."""
    return bool(Config.CARBON_INTERFACE_API_KEY)


def get_supported_capabilities():
    """Return safe public metadata describing which activities support live API estimates."""
    return {
        "configured": is_configured(),
        "provider": "carbon_interface_api",
        "supported_categories": {
            "electricity": {
                "supported": True,
                "supported_regions": ["US", "GB"],
                "unsupported_regions": ["IN"],
                "notes": "Supports US (with optional 2-letter state), GB, CA, and EU grids; India (IN) uses CEA local factors.",
            },
            "transport": {
                "supported": True,
                "supported_modes": ["flight_domestic", "flight_short", "flight_long", "car_petrol", "car_diesel", "car_hybrid"],
                "requirements": "Flights require 3-letter IATA airport codes; cars require a Carbon Interface vehicle_model_id.",
                "local_only_modes": ["car_electric", "motorcycle", "bus", "train", "metro", "bicycle", "walking"],
            },
            "food": {
                "supported": False,
                "notes": "Carbon Interface API v1 does not provide food lifecycle estimates; EcoTrack uses Poore & Nemecek (2018) / OWID local factors.",
            },
        },
    }


def _sanitize(text):
    """Ensure API key never appears in logs or returned error descriptions."""
    msg = str(text or "").strip()
    if Config.CARBON_INTERFACE_API_KEY:
        msg = msg.replace(Config.CARBON_INTERFACE_API_KEY, "[REDACTED]")
    return msg[:240]


def _extract_api_message(response):
    try:
        body = response.json()
        if isinstance(body, dict):
            if isinstance(body.get("message"), str) and body["message"].strip():
                return _sanitize(body["message"])
            if isinstance(body.get("errors"), list) and body["errors"]:
                return _sanitize(str(body["errors"][0]))
    except (ValueError, TypeError):
        pass
    return None


def _headers():
    return {
        "Authorization": f"Bearer {Config.CARBON_INTERFACE_API_KEY}",
        "Content-Type": "application/json",
    }


def _map_http_error(response):
    status = response.status_code
    api_msg = _extract_api_message(response)
    if status == 401:
        if api_msg and "email" in api_msg.lower() and "confirm" in api_msg.lower():
            return "Carbon Interface API email address is not yet confirmed (HTTP 401)"
        return "Carbon Interface API authentication failed (HTTP 401)"
    if status == 403:
        return "Carbon Interface API access forbidden (HTTP 403)"
    if status == 404:
        return "Carbon Interface resource not found (HTTP 404)"
    if status == 422:
        return f"Carbon Interface rejected input parameters (HTTP 422){f': {api_msg}' if api_msg else ''}"
    if status == 429:
        retry_after = response.headers.get("Retry-After")
        if retry_after:
            return f"Carbon Interface rate limit exceeded (HTTP 429, retry after {retry_after}s)"
        return "Carbon Interface rate limit exceeded (HTTP 429)"
    if status >= 500:
        return f"Carbon Interface service error (HTTP {status})"
    return f"Carbon Interface HTTP {status}"


def check_auth(timeout=8):
    """Verify API key validity via GET /api/v1/auth without creating an estimate."""
    if not is_configured():
        return False, "CARBON_INTERFACE_API_KEY is not configured"
    try:
        resp = requests.get(f"{API_BASE_URL}/auth", headers=_headers(), timeout=timeout)
        if resp.status_code == 200:
            return True, "Carbon Interface API key is valid and active"
        err = _map_http_error(resp)
        logger.warning("Carbon Interface /auth check failed (HTTP %s): %s", resp.status_code, _sanitize(err))
        return False, err
    except requests.Timeout:
        return False, "Carbon Interface API timed out"
    except requests.RequestException as exc:
        return False, f"Carbon Interface API unreachable ({exc.__class__.__name__})"


def _post_estimate(payload, timeout=8):
    """Send an authenticated estimate request to POST /api/v1/estimates."""
    if not is_configured():
        return None, "CARBON_INTERFACE_API_KEY not configured"

    try:
        response = requests.post(
            Config.CARBON_INTERFACE_API_URL,
            json=payload,
            headers=_headers(),
            timeout=timeout,
        )
        if response.status_code in (200, 201):
            body = response.json()
            data = body.get("data") or {}
            attrs = data.get("attributes") or {}
            carbon_kg = attrs.get("carbon_kg")
            if carbon_kg is not None:
                return {
                    "emissions_kg": round(float(carbon_kg), 4),
                    "carbon_g": attrs.get("carbon_g"),
                    "carbon_lb": attrs.get("carbon_lb"),
                    "carbon_mt": attrs.get("carbon_mt"),
                    "estimate_id": data.get("id"),
                    "estimated_at": attrs.get("estimated_at"),
                    "raw_attributes": attrs,
                }, None
            return None, "Carbon Interface response did not include carbon_kg"

        err_msg = _map_http_error(response)
        logger.warning(
            "Carbon Interface API error (type=%s, HTTP=%s): %s",
            payload.get("type"),
            response.status_code,
            _sanitize(err_msg),
        )
        return None, err_msg
    except requests.Timeout:
        logger.warning("Carbon Interface API request timed out (type=%s).", payload.get("type"))
        return None, "Carbon Interface API request timed out"
    except ValueError:
        logger.warning("Carbon Interface API returned non-JSON response (type=%s).", payload.get("type"))
        return None, "Carbon Interface API returned an invalid response"
    except requests.RequestException as exc:
        logger.warning("Carbon Interface API request failed (%s).", exc.__class__.__name__)
        return None, f"Carbon Interface unreachable ({exc.__class__.__name__})"


def estimate_electricity(kwh, country_code, state_code=None):
    """Estimate electricity emissions via Carbon Interface API v1."""
    country = (country_code or "").strip().lower()
    if country not in SUPPORTED_ELECTRICITY_COUNTRIES:
        return None, f"Country '{country_code}' is not supported by Carbon Interface electricity endpoint"

    payload = {
        "type": "electricity",
        "electricity_unit": "kwh",
        "electricity_value": float(kwh),
        "country": country,
    }
    if state_code and country in {"us", "ca"}:
        st = state_code.strip().lower()
        if len(st) == 2 and st.isalpha():
            payload["state"] = st

    return _post_estimate(payload)


def estimate_flight(departure_iata, destination_iata, passengers=1, cabin_class="economy"):
    """Estimate flight emissions via Carbon Interface API v1 using IATA airport codes."""
    dep = (departure_iata or "").strip().upper()
    dst = (destination_iata or "").strip().upper()
    if len(dep) != 3 or len(dst) != 3 or not dep.isalpha() or not dst.isalpha():
        return None, "Valid 3-letter departure and destination IATA codes are required"

    cabin = str(cabin_class or "economy").strip().lower()
    payload = {
        "type": "flight",
        "passengers": int(passengers),
        "legs": [
            {
                "departure_airport": dep,
                "destination_airport": dst,
            }
        ],
        "cabin_class": cabin if cabin in SUPPORTED_CABIN_CLASSES else "economy",
    }
    return _post_estimate(payload)


def estimate_vehicle(distance_km, vehicle_model_id):
    """Estimate vehicle emissions via Carbon Interface API v1 using a vehicle_model_id."""
    model_id = (vehicle_model_id or "").strip()
    if not model_id:
        return None, "vehicle_model_id is required for Carbon Interface vehicle estimates"

    payload = {
        "type": "vehicle",
        "distance_unit": "km",
        "distance_value": float(distance_km),
        "vehicle_model_id": model_id,
    }
    return _post_estimate(payload)


def list_vehicle_makes(timeout=8):
    """Fetch supported vehicle makes from GET /api/v1/vehicle_makes (cached)."""
    if not is_configured():
        return None, "CARBON_INTERFACE_API_KEY not configured"

    cached = _catalog_cache.get("vehicle_makes")
    if cached and (time.monotonic() - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1], None

    try:
        resp = requests.get(f"{API_BASE_URL}/vehicle_makes", headers=_headers(), timeout=timeout)
        if resp.status_code == 200:
            items = [
                {
                    "id": item.get("data", {}).get("id"),
                    "name": item.get("data", {}).get("attributes", {}).get("name"),
                    "number_of_models": item.get("data", {}).get("attributes", {}).get("number_of_models", 0),
                }
                for item in resp.json()
                if item.get("data", {}).get("id")
            ]
            items.sort(key=lambda x: (x["name"] or "").lower())
            _catalog_cache["vehicle_makes"] = (time.monotonic(), items)
            return items, None
        return None, _map_http_error(resp)
    except requests.RequestException as exc:
        return None, f"Carbon Interface unreachable ({exc.__class__.__name__})"


def list_vehicle_models(make_id, timeout=8):
    """Fetch vehicle models for a make from GET /api/v1/vehicle_makes/{make_id}/vehicle_models."""
    if not is_configured():
        return None, "CARBON_INTERFACE_API_KEY not configured"
    safe_make_id = (make_id or "").strip()
    if not safe_make_id or "/" in safe_make_id or "\\" in safe_make_id:
        return None, "Invalid vehicle make ID"

    cache_key = f"vehicle_models:{safe_make_id}"
    cached = _catalog_cache.get(cache_key)
    if cached and (time.monotonic() - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1], None

    try:
        resp = requests.get(
            f"{API_BASE_URL}/vehicle_makes/{safe_make_id}/vehicle_models",
            headers=_headers(),
            timeout=timeout,
        )
        if resp.status_code == 200:
            items = [
                {
                    "id": item.get("data", {}).get("id"),
                    "name": item.get("data", {}).get("attributes", {}).get("name"),
                    "year": item.get("data", {}).get("attributes", {}).get("year"),
                    "vehicle_make": item.get("data", {}).get("attributes", {}).get("vehicle_make"),
                }
                for item in resp.json()
                if item.get("data", {}).get("id")
            ]
            items.sort(key=lambda x: (-(x["year"] or 0), (x["name"] or "").lower()))
            _catalog_cache[cache_key] = (time.monotonic(), items)
            return items, None
        return None, _map_http_error(resp)
    except requests.RequestException as exc:
        return None, f"Carbon Interface unreachable ({exc.__class__.__name__})"
