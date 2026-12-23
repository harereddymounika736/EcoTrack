"""Documented greenhouse gas emission factors used by EcoTrack.

Every numerical factor in this file is taken from a published, peer-reviewed,
or government dataset. See EMISSION_FACTORS.md in the project root for full
methodology notes, scope definitions, and citation links.
"""

DEFRA_2024_SOURCE = (
    "UK Government DESNZ / DEFRA Greenhouse Gas Conversion Factors for "
    "Company Reporting (2024)"
)

OWID_POORE_NEMECEK_SOURCE = (
    "Poore, J. & Nemecek, T. (2018), Science — processed by Our World in Data "
    "(full supply-chain lifecycle, 100-year GWP)"
)

CEA_INDIA_SOURCE = (
    "Central Electricity Authority (CEA), CO2 Baseline Database for the "
    "Indian Power Sector, Version 20.0 (FY 2023–24), weighted average factor"
)

EPA_US_SOURCE = (
    "US EPA GHG Emission Factors Hub / eGRID national rough benchmark "
    "(~771.5 lb CO2/MWh); use Carbon Interface API for state-level values"
)


# ---------------------------------------------------------------------------
# Transportation emission factors (kg CO2e per km or per passenger-km)
# ---------------------------------------------------------------------------
TRANSPORT_FACTORS = {
    "car_petrol": {
        "label": "Car (Petrol — average)",
        "factor": 0.16450,
        "unit": "km",
        "basis": "vehicle-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Average petrol passenger car, direct emissions.",
        "carbon_interface_supported": True,
    },
    "car_diesel": {
        "label": "Car (Diesel — average)",
        "factor": 0.16984,
        "unit": "km",
        "basis": "vehicle-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Average diesel passenger car, direct emissions.",
        "carbon_interface_supported": True,
    },
    "car_hybrid": {
        "label": "Car (Hybrid — average)",
        "factor": 0.12607,
        "unit": "km",
        "basis": "vehicle-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Average hybrid passenger car, direct emissions.",
        "carbon_interface_supported": True,
    },
    "car_electric": {
        "label": "Car (Battery Electric / EV)",
        "factor": 0.0,
        "unit": "km",
        "basis": "vehicle-km",
        "source": DEFRA_2024_SOURCE,
        "notes": (
            "Zero direct tailpipe emissions. Log EV charging under Household "
            "Electricity to include grid emissions without double-counting."
        ),
        "carbon_interface_supported": False,
    },
    "motorcycle": {
        "label": "Motorcycle (Average)",
        "factor": 0.11367,
        "unit": "km",
        "basis": "vehicle-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Average motorbike, direct fuel combustion.",
        "carbon_interface_supported": False,
    },
    "bus": {
        "label": "Local Bus",
        "factor": 0.10846,
        "unit": "km",
        "basis": "passenger-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Average local bus per passenger-km.",
        "carbon_interface_supported": False,
    },
    "train": {
        "label": "Train (National Rail)",
        "factor": 0.03546,
        "unit": "km",
        "basis": "passenger-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "National rail per passenger-km.",
        "carbon_interface_supported": False,
    },
    "metro": {
        "label": "Metro / Underground Rail",
        "factor": 0.02781,
        "unit": "km",
        "basis": "passenger-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "London Underground benchmark per passenger-km.",
        "carbon_interface_supported": False,
    },
    "flight_domestic": {
        "label": "Flight (Domestic)",
        "factor": 0.22928,
        "unit": "km",
        "basis": "passenger-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Average passenger, with radiative forcing (RF).",
        "carbon_interface_supported": True,
    },
    "flight_short_haul": {
        "label": "Flight (Short-haul, Economy)",
        "factor": 0.12576,
        "unit": "km",
        "basis": "passenger-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Economy class, with radiative forcing (RF).",
        "carbon_interface_supported": True,
    },
    "flight_long_haul": {
        "label": "Flight (Long-haul, Economy)",
        "factor": 0.11704,
        "unit": "km",
        "basis": "passenger-km",
        "source": DEFRA_2024_SOURCE,
        "notes": "Economy class, with radiative forcing (RF).",
        "carbon_interface_supported": True,
    },
    "bicycle": {
        "label": "Bicycle",
        "factor": 0.0,
        "unit": "km",
        "basis": "passenger-km",
        "source": "Physical basis (zero direct combustion)",
        "notes": "Human-powered transport with zero operational emissions.",
        "carbon_interface_supported": False,
    },
    "walking": {
        "label": "Walking",
        "factor": 0.0,
        "unit": "km",
        "basis": "passenger-km",
        "source": "Physical basis (zero direct combustion)",
        "notes": "Human-powered transport with zero operational emissions.",
        "carbon_interface_supported": False,
    },
}


# ---------------------------------------------------------------------------
# Food consumption emission factors (kg CO2e per kg of food product)
#
# Note on `serving_size_g`:
#   These are standard reference portion weights used ONLY to convert a user's
#   "number of servings" input into kilograms before multiplying by the
#   documented Poore & Nemecek (2018) / OWID kg CO2e/kg emission factor.
#   The emission factor itself is never altered or invented.
# ---------------------------------------------------------------------------
FOOD_FACTORS = {
    "beef_herd": {
        "label": "Beef (beef herd)",
        "factor": 99.48,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Meat & Seafood",
    },
    "lamb": {
        "label": "Lamb & Mutton",
        "factor": 39.72,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Meat & Seafood",
    },
    "beef_dairy": {
        "label": "Beef (dairy herd)",
        "factor": 33.30,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Meat & Seafood",
    },
    "fish_farmed": {
        "label": "Fish (farmed)",
        "factor": 13.63,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Meat & Seafood",
    },
    "pork": {
        "label": "Pork (pig meat)",
        "factor": 12.31,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Meat & Seafood",
    },
    "chicken": {
        "label": "Chicken (poultry meat)",
        "factor": 9.87,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Meat & Seafood",
    },
    "cheese": {
        "label": "Cheese",
        "factor": 23.88,
        "unit": "kg",
        "serving_size_g": 30,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Dairy & Eggs",
    },
    "eggs": {
        "label": "Eggs",
        "factor": 4.67,
        "unit": "kg",
        "serving_size_g": 50,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Dairy & Eggs",
    },
    "milk": {
        "label": "Cow's Milk",
        "factor": 3.15,
        "unit": "kg",
        "serving_size_g": 240,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Dairy & Eggs",
    },
    "soy_milk": {
        "label": "Soy Milk",
        "factor": 0.98,
        "unit": "kg",
        "serving_size_g": 240,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Plant-Based Protein",
    },
    "tofu": {
        "label": "Tofu",
        "factor": 3.16,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Plant-Based Protein",
    },
    "pulses": {
        "label": "Beans, Lentils & Pulses",
        "factor": 1.79,
        "unit": "kg",
        "serving_size_g": 80,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Plant-Based Protein",
    },
    "peas": {
        "label": "Peas",
        "factor": 0.98,
        "unit": "kg",
        "serving_size_g": 80,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Plant-Based Protein",
    },
    "nuts": {
        "label": "Nuts",
        "factor": 0.43,
        "unit": "kg",
        "serving_size_g": 30,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Plant-Based Protein",
    },
    "rice": {
        "label": "Rice",
        "factor": 4.45,
        "unit": "kg",
        "serving_size_g": 75,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Grains & Staples",
    },
    "wheat_bread": {
        "label": "Wheat & Rye / Bread",
        "factor": 1.57,
        "unit": "kg",
        "serving_size_g": 60,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Grains & Staples",
    },
    "potatoes": {
        "label": "Potatoes",
        "factor": 0.46,
        "unit": "kg",
        "serving_size_g": 150,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Vegetables & Fruits",
    },
    "tomatoes": {
        "label": "Tomatoes",
        "factor": 2.09,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Vegetables & Fruits",
    },
    "root_vegetables": {
        "label": "Root Vegetables",
        "factor": 0.43,
        "unit": "kg",
        "serving_size_g": 100,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Vegetables & Fruits",
    },
    "bananas": {
        "label": "Bananas",
        "factor": 0.86,
        "unit": "kg",
        "serving_size_g": 120,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Vegetables & Fruits",
    },
    "apples": {
        "label": "Apples",
        "factor": 0.43,
        "unit": "kg",
        "serving_size_g": 150,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Vegetables & Fruits",
    },
    "citrus_fruit": {
        "label": "Citrus Fruit",
        "factor": 0.39,
        "unit": "kg",
        "serving_size_g": 130,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Vegetables & Fruits",
    },
    "dark_chocolate": {
        "label": "Dark Chocolate",
        "factor": 46.70,
        "unit": "kg",
        "serving_size_g": 30,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Beverages & Treats",
    },
    "coffee": {
        "label": "Coffee",
        "factor": 28.53,
        "unit": "kg",
        "serving_size_g": 15,
        "source": OWID_POORE_NEMECEK_SOURCE,
        "group": "Beverages & Treats",
    },
}


# ---------------------------------------------------------------------------
# Household electricity grid emission factors (kg CO2 or kg CO2e per kWh)
# ---------------------------------------------------------------------------
ELECTRICITY_FACTORS = {
    "IN": {
        "label": "India — National Grid Average",
        "factor": 0.727,
        "unit": "kWh",
        "metric": "kg CO2/kWh",
        "source": CEA_INDIA_SOURCE,
        "notes": "All-India weighted average including renewables (FY 2023–24).",
        "carbon_interface_country": None,  # Not supported by Carbon Interface API
    },
    "US": {
        "label": "United States — National Grid Benchmark",
        "factor": 0.350,
        "unit": "kWh",
        "metric": "kg CO2/kWh",
        "source": EPA_US_SOURCE,
        "notes": "National average rough benchmark; pass state code when Carbon Interface is enabled.",
        "carbon_interface_country": "us",
    },
    "GB": {
        "label": "United Kingdom — Grid Electricity",
        "factor": 0.20705,
        "unit": "kWh",
        "metric": "kg CO2e/kWh",
        "source": DEFRA_2024_SOURCE,
        "notes": "Scope 2 electricity generated (0.20493 kg CO2/kWh pure CO2 portion).",
        "carbon_interface_country": "gb",
    },
}


def get_all_factors():
    """Return all documented emission factors for API exposure and UI transparency."""
    return {
        "transport": TRANSPORT_FACTORS,
        "food": FOOD_FACTORS,
        "electricity": ELECTRICITY_FACTORS,
    }
