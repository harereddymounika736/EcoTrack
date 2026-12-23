"""Carbon emission calculation engine with strict input validation.

Uses Carbon Interface API v1 when credentials and supported parameters are
available; otherwise falls back cleanly to the documented local emission
factors in services/emission_factors.py. Every result clearly records which
calculation method and data source were used.
"""

from services.emission_factors import (
    TRANSPORT_FACTORS,
    FOOD_FACTORS,
    ELECTRICITY_FACTORS,
)
from services import carbon_interface


class ValidationError(ValueError):
    """Raised when user input fails domain validation."""


def _validate_positive_number(value, field_name, max_value=1_000_000):
    """Validate that value is a finite positive number within safe bounds."""
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc

    if num != num or num in (float("inf"), float("-inf")):
        raise ValidationError(f"{field_name} must be a finite number.")
    if num <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    if num > max_value:
        raise ValidationError(f"{field_name} cannot exceed {max_value:,}.")
    return num


def _validate_passengers(value):
    try:
        passengers = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Passengers must be a whole number.") from exc
    if passengers < 1 or passengers > 50:
        raise ValidationError("Passengers must be between 1 and 50.")
    return passengers


def calculate_transport(data):
    """Calculate transport CO2e emissions (kg).

    Expected fields:
        mode (str): key in TRANSPORT_FACTORS
        distance (float): distance travelled
        distance_unit (str): 'km' (default) or 'mi'
        passengers (int): passenger count (for flights/public transit or shared car)
        use_live_api (bool): optional flag to try Carbon Interface API when supported
        departure_airport (str): optional 3-letter IATA code for flights
        destination_airport (str): optional 3-letter IATA code for flights
        cabin_class (str): optional 'economy' | 'premium' | 'business' | 'first'
        vehicle_model_id (str): optional Carbon Interface vehicle_model_id
    """
    mode = str(data.get("mode", "")).strip().lower()
    if mode not in TRANSPORT_FACTORS:
        raise ValidationError(
            f"Unsupported transport mode '{mode}'. Choose from: {', '.join(TRANSPORT_FACTORS)}."
        )

    factor_meta = TRANSPORT_FACTORS[mode]
    distance_unit = str(data.get("distance_unit", "km")).strip().lower()
    if distance_unit not in {"km", "mi"}:
        raise ValidationError("distance_unit must be 'km' or 'mi'.")

    raw_distance = _validate_positive_number(data.get("distance"), "Distance", max_value=50_000)
    # Exact international mile definition: 1 mile = 1.609344 km
    distance_km = raw_distance * 1.609344 if distance_unit == "mi" else raw_distance
    passengers = _validate_passengers(data.get("passengers", 1))

    # Optional Carbon Interface API integration for supported activities
    use_live_api = bool(data.get("use_live_api", True))
    fallback_reason = None

    if use_live_api and carbon_interface.is_configured():
        if mode.startswith("flight_"):
            dep = str(data.get("departure_airport", "")).strip().upper()
            dst = str(data.get("destination_airport", "")).strip().upper()
            if len(dep) == 3 and len(dst) == 3 and dep.isalpha() and dst.isalpha():
                result, err = carbon_interface.estimate_flight(
                    dep, dst, passengers=passengers, cabin_class=data.get("cabin_class", "economy")
                )
                if result:
                    return {
                        "category": "transport",
                        "subcategory": mode,
                        "label": factor_meta["label"],
                        "quantity": round(distance_km, 2),
                        "unit": "km",
                        "passengers": passengers,
                        "emissions_kg": round(result["emissions_kg"], 3),
                        "factor_used": None,
                        "calculation_method": "carbon_interface_api",
                        "api_provider": "carbon_interface",
                        "external_estimate_id": result.get("estimate_id"),
                        "external_estimated_at": result.get("estimated_at"),
                        "fallback_used": False,
                        "fallback_reason": None,
                        "source": "Carbon Interface API v1 (flight estimate)",
                        "notes": f"Route {dep} → {dst} ({passengers} passenger(s), {data.get('cabin_class', 'economy')})",
                    }
                fallback_reason = err
        elif mode in {"car_petrol", "car_diesel", "car_hybrid"}:
            model_id = str(data.get("vehicle_model_id", "")).strip()
            if model_id:
                result, err = carbon_interface.estimate_vehicle(distance_km, model_id)
                if result:
                    emissions = result["emissions_kg"]
                    # Split across passengers if carpooling
                    per_person = emissions / passengers if passengers > 1 else emissions
                    return {
                        "category": "transport",
                        "subcategory": mode,
                        "label": factor_meta["label"],
                        "quantity": round(distance_km, 2),
                        "unit": "km",
                        "passengers": passengers,
                        "emissions_kg": round(per_person, 3),
                        "factor_used": None,
                        "calculation_method": "carbon_interface_api",
                        "api_provider": "carbon_interface",
                        "external_estimate_id": result.get("estimate_id"),
                        "external_estimated_at": result.get("estimated_at"),
                        "fallback_used": False,
                        "fallback_reason": None,
                        "source": "Carbon Interface API v1 (vehicle estimate)",
                        "notes": (
                            f"Vehicle model {model_id}"
                            + (f", split across {passengers} passengers" if passengers > 1 else "")
                        ),
                    }
                fallback_reason = err

    # Documented local DEFRA/DESNZ 2024 calculation
    base_emissions = distance_km * factor_meta["factor"]
    if factor_meta["basis"] == "passenger-km":
        emissions_kg = base_emissions * passengers
    else:
        # For vehicle-km (cars/motorcycles), carpooling divides vehicle emissions per person
        emissions_kg = base_emissions / passengers if passengers > 1 else base_emissions

    notes = factor_meta["notes"]
    if fallback_reason:
        notes = f"{notes} (Fallback used: {fallback_reason})"

    return {
        "category": "transport",
        "subcategory": mode,
        "label": factor_meta["label"],
        "quantity": round(distance_km, 2),
        "unit": "km",
        "passengers": passengers,
        "emissions_kg": round(emissions_kg, 3),
        "factor_used": factor_meta["factor"],
        "calculation_method": "local_documented_factor",
        "api_provider": None,
        "external_estimate_id": None,
        "external_estimated_at": None,
        "fallback_used": bool(fallback_reason),
        "fallback_reason": fallback_reason,
        "source": factor_meta["source"],
        "notes": notes,
    }


def calculate_food(data):
    """Calculate food consumption CO2e emissions (kg).

    Supports both:
      1. Weight input: `quantity` with `unit` in {'g', 'kg'}
      2. Servings input: `servings` (or `quantity` with `unit='servings'`)
         converted via the item's documented reference `serving_size_g`
         before multiplying by the Poore & Nemecek (2018) / OWID factor.
    """
    food_type = str(data.get("food_type", "")).strip().lower()
    if food_type not in FOOD_FACTORS:
        raise ValidationError(
            f"Unsupported food item '{food_type}'. Choose from: {', '.join(FOOD_FACTORS)}."
        )

    factor_meta = FOOD_FACTORS[food_type]

    # Allow explicit `servings` field OR `unit: "servings"`
    if data.get("servings") is not None:
        raw_qty = _validate_positive_number(data.get("servings"), "Number of servings", max_value=100)
        unit = "servings"
    else:
        unit = str(data.get("unit", "g")).strip().lower()
        if unit not in {"g", "kg", "servings", "serving"}:
            raise ValidationError("Food unit must be 'g', 'kg', or 'servings'.")
        if unit == "serving":
            unit = "servings"
        max_val = 100 if unit == "servings" else (50_000 if unit == "g" else 50)
        raw_qty = _validate_positive_number(data.get("quantity"), "Food quantity", max_value=max_val)

    # Convert input quantity into kilograms before applying the documented kg CO2e/kg factor
    if unit == "servings":
        serving_size_g = factor_meta["serving_size_g"]
        quantity_kg = (raw_qty * serving_size_g) / 1000.0
        notes = (
            f"Food group: {factor_meta['group']}. "
            f"{raw_qty:g} serving(s) × {serving_size_g} g standard portion = {quantity_kg:.3f} kg."
        )
    elif unit == "g":
        quantity_kg = raw_qty / 1000.0
        notes = f"Food group: {factor_meta['group']}. Supply-chain lifecycle emissions."
    else:
        quantity_kg = raw_qty
        notes = f"Food group: {factor_meta['group']}. Supply-chain lifecycle emissions."

    emissions_kg = quantity_kg * factor_meta["factor"]

    return {
        "category": "food",
        "subcategory": food_type,
        "label": factor_meta["label"],
        "quantity": round(quantity_kg, 3),
        "unit": "kg",
        "original_quantity": raw_qty,
        "original_unit": unit,
        "emissions_kg": round(emissions_kg, 3),
        "factor_used": factor_meta["factor"],
        "calculation_method": "local_documented_factor",
        "api_provider": None,
        "external_estimate_id": None,
        "external_estimated_at": None,
        "fallback_used": False,
        "fallback_reason": None,
        "source": factor_meta["source"],
        "notes": notes,
    }


def calculate_electricity(data):
    """Calculate household electricity CO2/CO2e emissions (kg).

    Expected fields:
        kwh (float): electricity consumed in kilowatt-hours
        region (str): 'IN' | 'US' | 'GB'
        state (str): optional 2-letter US state code for Carbon Interface API
        use_live_api (bool): optional flag to try Carbon Interface API when supported
    """
    kwh = _validate_positive_number(data.get("kwh"), "Electricity consumption (kWh)", max_value=100_000)
    region = str(data.get("region", "IN")).strip().upper()
    if region not in ELECTRICITY_FACTORS:
        raise ValidationError(
            f"Unsupported electricity region '{region}'. Choose from: {', '.join(ELECTRICITY_FACTORS)}."
        )

    factor_meta = ELECTRICITY_FACTORS[region]
    state = str(data.get("state", "")).strip().upper() or None
    use_live_api = bool(data.get("use_live_api", True))
    fallback_reason = None

    ci_country = factor_meta.get("carbon_interface_country")
    if use_live_api and ci_country and carbon_interface.is_configured():
        result, err = carbon_interface.estimate_electricity(kwh, ci_country, state_code=state)
        if result:
            location_label = f"{region}-{state}" if state else region
            return {
                "category": "electricity",
                "subcategory": region,
                "label": f"{factor_meta['label']}" + (f" ({state})" if state else ""),
                "quantity": round(kwh, 2),
                "unit": "kWh",
                "emissions_kg": round(result["emissions_kg"], 3),
                "factor_used": round(result["emissions_kg"] / kwh, 5) if kwh else None,
                "calculation_method": "carbon_interface_api",
                "api_provider": "carbon_interface",
                "external_estimate_id": result.get("estimate_id"),
                "external_estimated_at": result.get("estimated_at"),
                "fallback_used": False,
                "fallback_reason": None,
                "source": f"Carbon Interface API v1 (electricity grid: {location_label})",
                "notes": "Live grid intensity estimate from Carbon Interface API v1.",
            }
        fallback_reason = err

    emissions_kg = kwh * factor_meta["factor"]
    notes = factor_meta["notes"]
    if fallback_reason:
        notes = f"{notes} (Fallback used: {fallback_reason})"

    return {
        "category": "electricity",
        "subcategory": region,
        "label": factor_meta["label"],
        "quantity": round(kwh, 2),
        "unit": "kWh",
        "emissions_kg": round(emissions_kg, 3),
        "factor_used": factor_meta["factor"],
        "calculation_method": "local_documented_factor",
        "api_provider": None,
        "external_estimate_id": None,
        "external_estimated_at": None,
        "fallback_used": bool(fallback_reason),
        "fallback_reason": fallback_reason,
        "source": factor_meta["source"],
        "notes": notes,
    }


def calculate_total_emissions(transport_kg=0.0, food_kg=0.0, electricity_kg=0.0):
    """Add all three category emissions safely, rejecting negative or invalid numbers."""
    values = {}
    for name, raw in (
        ("transport_kg", transport_kg),
        ("food_kg", food_kg),
        ("electricity_kg", electricity_kg),
    ):
        try:
            num = float(raw)
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"{name} must be a valid number.") from exc
        if num != num or num in (float("inf"), float("-inf")):
            raise ValidationError(f"{name} must be a finite number.")
        if num < 0:
            raise ValidationError(f"{name} cannot be negative.")
        values[name] = round(num, 3)

    total = round(
        values["transport_kg"] + values["food_kg"] + values["electricity_kg"], 3
    )
    return {**values, "total_kg": total}


def calculate_combined_footprint(data):
    """Calculate a combined footprint by adding transport, food, and electricity.

    Each section in `data` (`transport`, `food`, `electricity`) is optional;
    any provided section is calculated by its dedicated Python module function.
    """
    breakdown = {}
    transport_kg = 0.0
    food_kg = 0.0
    electricity_kg = 0.0

    if data.get("transport"):
        t_res = calculate_transport(data["transport"])
        breakdown["transport"] = t_res
        transport_kg = t_res["emissions_kg"]

    if data.get("food"):
        f_res = calculate_food(data["food"])
        breakdown["food"] = f_res
        food_kg = f_res["emissions_kg"]

    if data.get("electricity"):
        e_res = calculate_electricity(data["electricity"])
        breakdown["electricity"] = e_res
        electricity_kg = e_res["emissions_kg"]

    if not breakdown:
        raise ValidationError(
            "Provide at least one of 'transport', 'food', or 'electricity' to calculate."
        )

    totals = calculate_total_emissions(transport_kg, food_kg, electricity_kg)
    return {**totals, "breakdown": breakdown}


def calculate_emission(category, data):
    """Dispatch calculation request to the right category engine."""
    cat = str(category or "").strip().lower()
    if cat == "transport":
        return calculate_transport(data)
    if cat == "food":
        return calculate_food(data)
    if cat == "electricity":
        return calculate_electricity(data)
    if cat == "combined":
        return calculate_combined_footprint(data)
    raise ValidationError(
        "Category must be one of: 'transport', 'food', 'electricity', or 'combined'."
    )
