# EcoTrack: AI-Powered Personal Carbon Footprint Monitoring and Sustainability Recommendation System

EcoTrack is a full-stack web application designed for monitoring everyday carbon emissions across **transportation**, **food consumption**, and **household electricity**, visualizing trends and carbon budgets, earning **achievement badges**, and receiving **personalised AI sustainability recommendations** powered by **Groq AI**.

---

## Features

- **Modern Home Page** introducing the project, features, and transparent emission factor sources.
- **User Registration & Login** with salted password hashing (`Werkzeug`) and signed JWT sessions.
- **Interactive Dashboard** with monthly/weekly KPIs, carbon budget progress bar, Recharts trend & pie charts, and recent activity logs.
- **Multi-Category Activity Tracker**:
  - **Transportation**: petrol/diesel/hybrid/electric cars, motorcycles, local bus, train, metro, domestic/short-haul/long-haul flights, bicycle, and walking (supports km/miles and carpooling splits).
  - **Food Consumption**: 24 food items measured in grams or kilograms using full supply-chain lifecycle emission factors.
  - **Household Electricity**: kWh tracking with regional grid factors for **India (CEA)**, **United States (EPA)**, and **United Kingdom (DESNZ)**.
- **Live Emission Preview** before saving an activity, showing the exact factor, calculation method, and source.
- **Weekly & Monthly Emission History** with stacked bar charts, trend lines, category filters, entry deletion, and **CSV export**.
- **Monthly Carbon Budget Tracking** with `On Track`, `Approaching Limit`, and `Budget Exceeded` states.
- **Achievement Badges** computed from real user data (milestones, eco commutes, plant-forward eating, energy logging, streaks, and budget guardian).
- **AI Sustainability Coach (Groq API)** analyzing the user's real last 30 days of logged emissions with a smart rule-based fallback if no API key is set.
- **Responsive Design** built with a modern green-and-white Tailwind CSS sustainability theme.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React.js (Vite), JavaScript, Tailwind CSS, Recharts, React Router, Lucide Icons |
| **Backend** | Python, Flask, Flask-CORS, REST APIs, PyJWT, Werkzeug |
| **Database** | Google Firebase Firestore (with automatic local JSON fallback for instant beginner setup) |
| **AI** | Groq API (`llama-3.3-70b-versatile`) with data-driven fallback |
| **Calculations** | Python engine using documented emission factors ([EMISSION_FACTORS.md](EMISSION_FACTORS.md)) + optional Carbon Interface API v1 |

---

## Project Structure

```text
EcoTrack/
├── README.md                          # Setup and run guide (this file)
├── EMISSION_FACTORS.md                # Scientific sources & citations for every emission factor
├── backend/
│   ├── app.py                         # Flask app entry point, CORS, blueprints & health check
│   ├── config.py                      # Environment variable configuration loader
│   ├── requirements.txt               # Python package dependencies
│   ├── .env.example                   # Template for secret environment variables
│   ├── middleware/
│   │   └── auth.py                    # Password hashing, JWT creation & route protection
│   ├── routes/
│   │   ├── auth_routes.py             # /api/auth/register, /login, /me
│   │   ├── emission_routes.py         # /api/emissions, /calculate, /factors
│   │   ├── analytics_routes.py        # /api/analytics/summary, /history, /badges
│   │   └── ai_routes.py               # /api/ai/recommendations
│   └── services/
│       ├── emission_factors.py        # Documented factors & source metadata
│       ├── calculator.py              # Carbon calculation & input validation engine
│       ├── carbon_interface.py        # Optional Carbon Interface API v1 client
│       ├── ai_recommendations.py      # Groq AI client + rule-based fallback
│       ├── badges.py                  # Achievement badge evaluator
│       └── database.py                # Firebase Firestore + local JSON fallback store
└── frontend/
    ├── package.json
    ├── vite.config.js                 # Vite dev server with /api proxy to Flask
    ├── tailwind.config.js             # Custom eco green/white theme
    ├── .env.example
    └── src/
        ├── api/client.js              # Centralized fetch helper (no secrets in frontend!)
        ├── context/AuthContext.jsx    # Auth state management
        ├── utils/formatters.js        # Number/date formatting & CSV export
        ├── components/                # Reusable UI: Navbar, Footer, Charts, Cards, Badges
        └── pages/                     # Home, Login, Register, Dashboard, Track, History, AI Coach, Badges, Settings
```

---

## Prerequisites (Beginner Setup)

Before running EcoTrack, install these two tools (if not already installed):

1. **Python 3.10+** — Download from <https://www.python.org/downloads/>
   - **Windows tip:** Check **"Add Python to PATH"** during installation!
2. **Node.js 18+ (LTS)** — Download from <https://nodejs.org/> (includes `npm`).

Verify installation in a new terminal:

```bash
python --version
node --version
npm --version
```

---

## Step-by-Step Installation & Running Locally

You will use **two separate terminal windows**: one for the **backend (Flask)** and one for the **frontend (React)**.

### Terminal 1 — Start the Backend (Flask API)

```powershell
# 1. Go into the backend folder
cd backend

# 2. Create a Python virtual environment
python -m venv venv

# 3. Activate the virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# (On macOS/Linux use: source venv/bin/activate)

# 4. Install Python dependencies
pip install -r requirements.txt

# 5. Create your .env file from the example template
Copy-Item .env.example .env
# (On macOS/Linux use: cp .env.example .env)

# 6. Start the Flask server
python app.py
```

The backend API will run at **http://localhost:5000**.
You can test it in your browser by opening: **http://localhost:5000/api/health**

> **Tip:** Generate a strong `JWT_SECRET_KEY` and paste it into `backend/.env`:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

---

### Terminal 2 — Start the Frontend (React + Vite)

```powershell
# 1. Go into the frontend folder
cd frontend

# 2. Install JavaScript packages
npm install

# 3. Start the Vite development server
npm run dev
```

Open **http://localhost:5173** in your browser! Vite automatically forwards `/api/*` requests to your Flask backend on port `5000`.

---

## Connecting External Services (Optional & Recommended for Full Demo)

EcoTrack works **immediately out of the box** using transparent documented fallbacks so you can test and demo right away. Whenever you are ready to connect the live cloud services, edit **`backend/.env`** (never commit `.env` or paste keys in frontend code):

### 1. Firebase Firestore (Cloud Database)
1. Go to <https://console.firebase.google.com/> and create a project.
2. Open **Build → Firestore Database → Create database** (start in test mode for development).
3. Go to **Project Settings → Service accounts → Generate new private key**.
4. Save the downloaded JSON file as `backend/serviceAccountKey.json` (already ignored by `.gitignore`).
5. In `backend/.env`, set:
   ```env
   FIREBASE_CREDENTIALS_PATH=./serviceAccountKey.json
   ```
6. Restart the Flask server. Visit `/settings` in the app (or `/api/health`) to confirm it shows **Firebase Firestore**.

### 2. Groq AI API (Personalised Recommendations)
1. Sign up and create a free API key at <https://console.groq.com/keys>.
2. In `backend/.env`, set:
   ```env
   GROQ_API_KEY=gsk_your_real_key_here
   GROQ_MODEL=llama-3.3-70b-versatile
   ```
3. Restart Flask. The **AI Coach** page will switch from `Local Fallback Mode` to `Groq AI Live`.

### 3. Carbon Interface API v1 (Optional Live Emission Estimates)
1. Obtain an API key from <https://www.carboninterface.com/>.
2. In `backend/.env`, set:
   ```env
   CARBON_INTERFACE_API_KEY=your_carbon_interface_key_here
   ```
3. When configured, EcoTrack will use Carbon Interface for supported **US/UK electricity estimates**, **flights** (when IATA codes like `DEL` / `BOM` are supplied), and **specific vehicle model IDs**. All other calculations (including Indian electricity grid and food items) continue using the documented emission factors.

---

## Fallback Behavior Summary

| Integration | When Key/Credentials Are Present | Fallback When Unavailable |
| :--- | :--- | :--- |
| **Firebase Firestore** | Persists to cloud `users`, `emissions`, `recommendations` collections | Thread-safe local JSON file at `backend/data/ecotrack_local.json` |
| **Groq AI API** | Calls `llama-3.3-70b-versatile` on Groq Cloud | Data-driven rule-based engine analyzing the user's real logged activities |
| **Carbon Interface API** | Live v1 estimates for supported electricity/flight/vehicle inputs | Documented UK DESNZ 2024, India CEA v20.0, and US EPA factors |

---

## REST API Overview

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/health` | Public | Server & integration status (never reveals keys) |
| `POST` | `/api/auth/register` | Public | Create user account |
| `POST` | `/api/auth/login` | Public | Log in and receive JWT |
| `GET` | `/api/auth/me` | JWT | Fetch user profile |
| `PUT` | `/api/auth/me` | JWT | Update name, monthly budget, or electricity region |
| `GET` | `/api/emissions/factors` | Public | List documented emission factors and sources |
| `POST` | `/api/emissions/calculate` | JWT | Preview single-category or `combined` calculation without saving |
| `GET` | `/api/emissions` | JWT | List user emissions (supports `category`, `start_date`, `end_date`) |
| `POST` | `/api/emissions` | JWT | Calculate & save a new emission entry (any category) |
| `POST` | `/api/emissions/transport` | JWT | Add a transportation activity |
| `POST` | `/api/emissions/food` | JWT | Add a food consumption activity (`g`, `kg`, or `servings`) |
| `POST` | `/api/emissions/electricity` | JWT | Add household electricity consumption (`kWh`) |
| `GET` | `/api/emissions/totals` | JWT | Retrieve combined totals (`transport_kg + food_kg + electricity_kg`) |
| `DELETE` | `/api/emissions/<id>` | JWT | Delete an emission entry owned by the user |
| `GET` | `/api/budget` | JWT | Get monthly carbon budget limit, usage, remaining, and status |
| `PUT` | `/api/budget` | JWT | Update monthly carbon budget (`monthly_budget_kg > 0`) |
| `GET` | `/api/analytics/summary` | JWT | Dashboard KPIs, budget progress, category breakdown |
| `GET` | `/api/analytics/history?period=weekly\|monthly` | JWT | Time-series data for Recharts |
| `GET` | `/api/analytics/badges` | JWT | Evaluate achievement badges & streaks |
| `POST` | `/api/ai/recommendations` | JWT | Generate & save AI sustainability plan |
| `GET` | `/api/ai/recommendations` | JWT | List past AI recommendation sessions |

### Running Backend Calculation & API Tests

```powershell
cd backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Security Practices Implemented

- Zero API keys or database credentials in frontend code.
- `.env` and `serviceAccountKey.json` are excluded via `.gitignore`.
- Passwords are stored as salted cryptographic hashes via `Werkzeug`.
- All user data routes require a valid JWT and strictly filter records by `user_id`.
- Server-side input validation rejects negative, non-numeric, or out-of-range inputs.

---

## Troubleshooting for Beginners

- **`python` is not recognized**: Reinstall Python and check **"Add Python to PATH"**, or try `py -m venv venv`.
- **PowerShell blocks `Activate.ps1`**: Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once in PowerShell.
- **"Unable to reach the EcoTrack server"**: Ensure Terminal 1 (`python app.py`) is running without errors on port `5000`.
- **Port 5000 already in use**: Change `PORT=5001` in `backend/.env` and update the proxy target in `frontend/vite.config.js`.
