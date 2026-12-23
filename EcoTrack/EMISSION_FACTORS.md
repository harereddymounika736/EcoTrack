# Documented Emission Factors Reference

EcoTrack does **not** invent emission factors. Every default factor used by `backend/services/emission_factors.py` is cited below with its exact unit, scope/basis, and source.

---

## 1. Transportation (`kg CO₂e` per km or passenger-km)

**Primary Source:** UK Government DESNZ / DEFRA *Greenhouse Gas Conversion Factors for Company Reporting (2024)*.

| Key | Mode | Factor | Unit / Basis | Notes |
| :--- | :--- | ---: | :--- | :--- |
| `car_petrol` | Car (Petrol — average) | `0.16450` | kg CO₂e / vehicle-km | Direct emissions |
| `car_diesel` | Car (Diesel — average) | `0.16984` | kg CO₂e / vehicle-km | Direct emissions |
| `car_hybrid` | Car (Hybrid — average) | `0.12607` | kg CO₂e / vehicle-km | Direct emissions |
| `car_electric` | Car (Battery Electric / EV) | `0.00000` | kg CO₂e / vehicle-km | Direct tailpipe only; log charging kWh under Electricity to avoid double-counting |
| `motorcycle` | Motorcycle (Average) | `0.11367` | kg CO₂e / vehicle-km | Direct fuel combustion |
| `bus` | Local Bus | `0.10846` | kg CO₂e / passenger-km | Average local bus |
| `train` | Train (National Rail) | `0.03546` | kg CO₂e / passenger-km | National rail |
| `metro` | Metro / Underground Rail | `0.02781` | kg CO₂e / passenger-km | London Underground benchmark |
| `flight_domestic` | Flight (Domestic) | `0.22928` | kg CO₂e / passenger-km | Average passenger, with radiative forcing (RF) |
| `flight_short_haul` | Flight (Short-haul, Economy) | `0.12576` | kg CO₂e / passenger-km | Economy class, with radiative forcing (RF) |
| `flight_long_haul` | Flight (Long-haul, Economy) | `0.11704` | kg CO₂e / passenger-km | Economy class, with radiative forcing (RF) |
| `bicycle` | Bicycle | `0.00000` | kg CO₂e / passenger-km | Human-powered (zero direct combustion) |
| `walking` | Walking | `0.00000` | kg CO₂e / passenger-km | Human-powered (zero direct combustion) |

**Distance conversion:** Miles are converted to kilometers using the exact international mile definition (`1 mi = 1.609344 km`).

**Carpooling rule:** For vehicle-km modes (cars and motorcycles), entering `passengers > 1` divides the vehicle's total emissions equally among passengers. For passenger-km modes (bus, train, metro, flights), emissions scale by the number of passengers entered.

---

## 2. Food Consumption (`kg CO₂e` per kg of food product)

**Primary Source:** Poore, J. & Nemecek, T. (2018), *Science* — processed and published by *Our World in Data* (full supply-chain lifecycle emissions including land use change, farming, animal feed, processing, transport, retail, and packaging; 100-year GWP).

| Key | Food Product | Factor (`kg CO₂e / kg`) | Group |
| :--- | :--- | ---: | :--- |
| `beef_herd` | Beef (beef herd) | `99.48` | Meat & Seafood |
| `dark_chocolate` | Dark Chocolate | `46.70` | Beverages & Treats |
| `lamb` | Lamb & Mutton | `39.72` | Meat & Seafood |
| `beef_dairy` | Beef (dairy herd) | `33.30` | Meat & Seafood |
| `coffee` | Coffee | `28.53` | Beverages & Treats |
| `cheese` | Cheese | `23.88` | Dairy & Eggs |
| `fish_farmed` | Fish (farmed) | `13.63` | Meat & Seafood |
| `pork` | Pork (pig meat) | `12.31` | Meat & Seafood |
| `chicken` | Chicken (poultry meat) | `9.87` | Meat & Seafood |
| `eggs` | Eggs | `4.67` | Dairy & Eggs |
| `rice` | Rice | `4.45` | Grains & Staples |
| `tofu` | Tofu | `3.16` | Plant-Based Protein |
| `milk` | Cow's Milk | `3.15` | Dairy & Eggs |
| `tomatoes` | Tomatoes | `2.09` | Vegetables & Fruits |
| `pulses` | Beans, Lentils & Pulses | `1.79` | Plant-Based Protein |
| `wheat_bread` | Wheat & Rye / Bread | `1.57` | Grains & Staples |
| `peas` | Peas | `0.98` | Plant-Based Protein |
| `soy_milk` | Soy Milk | `0.98` | Plant-Based Protein |
| `bananas` | Bananas | `0.86` | Vegetables & Fruits |
| `potatoes` | Potatoes | `0.46` | Vegetables & Fruits |
| `root_vegetables` | Root Vegetables | `0.43` | Vegetables & Fruits |
| `apples` | Apples | `0.43` | Vegetables & Fruits |
| `nuts` | Nuts | `0.43` | Plant-Based Protein |
| `citrus_fruit` | Citrus Fruit | `0.39` | Vegetables & Fruits |

*Food quantities entered in grams (`g`) are converted to kilograms (`kg`) by dividing by `1000`. When entered as **number of servings** (`servings` or `unit: "servings"`), EcoTrack converts servings to kg using each item's standard reference portion weight (`serving_size_g` in `backend/services/emission_factors.py`, e.g., `100 g` for meat/poultry/fish/tofu, `30 g` for cheese/nuts/dark chocolate, `50 g` for an egg, `240 g` for milk/soy milk, `75 g` dry rice, `80 g` pulses/peas) before multiplying by the exact Poore & Nemecek (2018) / Our World in Data `kg CO₂e/kg` factor.*

---

## 3. Household Electricity (per `kWh`)

| Region Code | Grid | Factor | Metric | Source |
| :--- | :--- | ---: | :--- | :--- |
| `IN` | India — National Grid Average | `0.727` | kg CO₂ / kWh | Central Electricity Authority (CEA), *CO₂ Baseline Database for the Indian Power Sector*, Version 20.0 (FY 2023–24), all-India weighted average (0.727 tCO₂/MWh) |
| `US` | United States — National Grid Benchmark | `0.350` | kg CO₂ / kWh | US EPA GHG Emission Factors Hub / eGRID rough national benchmark (~771.5 lb CO₂/MWh); use Carbon Interface API with a 2-letter state code for state-level accuracy |
| `GB` | United Kingdom — Grid Electricity | `0.20705` | kg CO₂e / kWh | UK DESNZ / DEFRA *GHG Conversion Factors (2024)*, Scope 2 electricity generated (0.20493 kg CO₂/kWh pure CO₂ portion) |

---

## 4. Optional Live API: Carbon Interface API v1

When `CARBON_INTERFACE_API_KEY` is configured in `backend/.env`, EcoTrack calls `POST https://www.carboninterface.com/api/v1/estimates` for:
1. **Electricity** (`type: "electricity"`) for supported countries (`US`, `GB`, etc., with optional US state code).
2. **Flights** (`type: "flight"`) when 3-letter departure and destination IATA airport codes are provided.
3. **Vehicles** (`type: "vehicle"`) when a specific Carbon Interface `vehicle_model_id` is supplied via the API.

Every response and saved database entry records `calculation_method` as either `carbon_interface_api` or `local_documented_factor` along with its exact `source`.
