# ArogyaMitra-AI

> *Your health, your language, your voice.*

Minimal, beginner-friendly starter project for **ArogyaMitra-AI** using FastAPI, SQLAlchemy + lightweight SQLite (optional PostgreSQL), and a responsive HTML/CSS/JS frontend—built to run comfortably on an 8 GB RAM laptop with zero extra packages required.

> **Healthcare Safety Notice:** ArogyaMitra-AI provides general health information only. It must **not** independently diagnose medical conditions, invent medical facts, or prescribe medicines or dosages. In a medical emergency, contact local emergency services immediately (e.g., **108 / 112** in India).

## Project Structure

```text
ArogyaMitra-AI/
├── app/
│   ├── __init__.py
│   ├── assistant.py     # Configurable AI provider client + localized safe fallbacks
│   ├── auth.py          # Patient register, login, logout, protected dashboard routes
│   ├── config.py        # Environment settings (SQLite default, optional PostgreSQL & AI)
│   ├── database.py      # SQLAlchemy ORM models (Patient, PatientSession)
│   ├── main.py          # FastAPI app, routers, /health, /api/chat, static frontend
│   ├── safety.py        # Multilingual safety guard, disclaimers, and system prompt
│   └── security.py      # Salted scrypt password hashing + opaque SHA-256 session tokens
├── frontend/
│   ├── index.html       # Responsive homepage + login/signup/patient dashboard
│   ├── styles.css       # Accessible responsive CSS (large text, readable font, high contrast)
│   └── app.js           # Multilingual UI, voice input, chat API, auth/dashboard logic
├── .env.example         # Example environment configuration (no real keys)
├── .gitignore
├── requirements.txt     # Versions matching the existing .venv
└── README.md
```

## Supported Languages
- English (`en`)
- Telugu (`te` — తెలుగు)
- Hindi (`hi` — हिन्दी)
- Kannada (`kn` — ಕನ್ನಡ)
- Tamil (`ta` — தமிழ்)
- Malayalam (`ml` — മലയാളം)

## Setup (using existing `.venv`)

No new packages are required.

1. (Optional) Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. By default, patient accounts and sessions use local SQLite (`arogyamitra.db`, ignored by git). Leave `DATABASE_URL` empty to keep SQLite.
3. Leave `AI_PROVIDER=none` for **Safe Fallback Mode** (no API key required).
4. Keep `COOKIE_SECURE=false` for local HTTP (`http://127.0.0.1:8000`); set `COOKIE_SECURE=true` behind HTTPS in production.

## Run the Application

From `c:\Users\rajit\Desktop\ArogyaMitra-AI` in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Or after activating `.venv`:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

## Endpoints
- Homepage & Patient Account UI: `http://127.0.0.1:8000/`
- Health check: `GET http://127.0.0.1:8000/health`
- Assistant metadata: `GET http://127.0.0.1:8000/api/assistant/info`
- Health chat API: `POST http://127.0.0.1:8000/api/chat`
- **Patient Auth & Protected Dashboard:**
  - `POST /api/auth/register` — create account (salted `scrypt` password hash, duplicate email returns `409`)
  - `POST /api/auth/login` — verify credentials, issue `HttpOnly` `SameSite=Lax` session cookie
  - `POST /api/auth/logout` — revoke session in SQLite and clear cookie
  - `GET /api/auth/session` — non-error auth check for UI state
  - `GET /api/auth/me` *(protected)* — returns current patient profile (`401` when signed out)
  - `GET /api/dashboard` *(protected)* — patient dashboard data (`401` when signed out)
  - `PATCH /api/dashboard/preferences` *(protected)* — update name or preferred language
- Interactive API docs: `http://127.0.0.1:8000/docs`

## Privacy & Security Notes
- Accounts store only **name, email, salted `scrypt` password hash, and preferred language**—no unnecessary sensitive medical data.
- Plain-text passwords and raw session tokens are never stored in the database (`patient_sessions` stores only SHA-256 token hashes).
- Multilingual emergency and diagnosis/prescription safety guards run before any AI provider call.
