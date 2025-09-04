# AI LeadGen for Marketing Agencies (MVP)


This repo is a starter MVP that searches business leads (Google Places) and generates outreach using OpenAI.


## What's included


- `backend/` - FastAPI backend (endpoints: `/api/leads/search`, `/api/outreach/generate`)

- `frontend/` - Simple static HTML UI that talks to the backend

- `docker-compose.yml` - Run both services locally via Docker

- `.env.example` - environment variable template


## Quick local run (no Docker)


1. Python 3.11+ recommended.


```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # macOS / Linux
.venv\Scripts\activate     # Windows (PowerShell)
pip install -r requirements.txt
cp ../.env.example .env
# edit .env and set your API keys
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Then open `frontend/index.html` in your browser (or use Docker instructions below to serve it on port 8080).

## Run with Docker (recommended)

Make sure Docker & docker-compose are installed, then from project root:

```bash
cp .env.example .env
# edit .env and set keys
docker-compose up --build
```

- Backend: http://127.0.0.1:8000
- Frontend: http://127.0.0.1:8080

## Uploading to GitHub (push your local repo)

1. Create a new repository on GitHub (don't initialize with README or .gitignore).
2. From project root:

```bash
git init
git add .
git commit -m "Initial AI LeadGen MVP"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

If you prefer SSH, use the SSH remote URL instead.

## Host the frontend (simple)

- Option 1: GitHub Pages — push `frontend/` to `gh-pages` branch or use static site options.
- Option 2: Host static `frontend/` on Netlify / Vercel by connecting your GitHub repo.

## Host the backend (recommended providers)

- Render / Railway / Fly.io / Heroku: create a new web service and point it at your GitHub repo; set environment variables (GOOGLE_PLACES_API_KEY, OPENAI_API_KEY). Choose the Docker option or use the build commands.

Example (Render):
- Create a new Web Service -> Connect GitHub -> Select repo and root `backend/` -> set build command `pip install -r requirements.txt` and start command `uvicorn main:app --host 0.0.0.0 --port $PORT`.

## Notes & next steps

- Add rate limits and per-user quotas before offering this publicly.
- Consider adding user accounts, Stripe billing, and queues for large runs.
- The OpenAI and Google Places APIs cost money — monitor usage.

