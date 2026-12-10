# LeadPilot AI

LeadPilot AI is an enquiry automation backend for small businesses. It receives customer enquiries (from a website form or another system), saves each one exactly once, and queues it for processing, so that no enquiry is ever lost or duplicated, even when the same request is sent twice. Later stages will sort enquiries and draft replies with AI for staff to approve. It is built with FastAPI and PostgreSQL as part of a 90-day AI engineering journey (see [JOURNEY.md](JOURNEY.md)).

## Run locally

```bash
docker compose up -d                 # start PostgreSQL
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Then open http://localhost:8000/docs

### Run the app in Docker (used on this Windows PC)

On this PC, Windows Smart App Control blocks the PostgreSQL driver DLLs that `psycopg` needs, so `uvicorn` can't reach the database when run directly on Windows. Instead the app runs inside a Linux Python container on the same Docker network as the database. `main.py` doesn't change: only `DATABASE_URL` points at the `db` container.

First time (creates the container):

```powershell
docker compose up -d
docker run -d --name leadpilot-app --network leadpilot-ai_default -p 127.0.0.1:8000:8000 `
  -v "${PWD}:/app" -v leadpilot_venv:/venv -w /app `
  -e DATABASE_URL=postgresql+psycopg://leadpilot:leadpilot@db:5432/leadpilot `
  -e WATCHFILES_FORCE_POLLING=true `
  python:3.14-slim sh -c "python -m venv /venv && /venv/bin/pip install -q -r requirements.txt && exec /venv/bin/uvicorn main:app --reload --host 0.0.0.0 --reload-exclude '.venv/*'"
```

Every day after that:

```powershell
docker compose up -d          # database
docker start leadpilot-app    # app (auto-reloads when you edit main.py)
docker logs -f leadpilot-app  # watch the app's output; Ctrl+C stops watching, not the app
docker stop leadpilot-app     # stop the app
```

Note: the local Windows service `postgresql-x64-16` was stopped and set to Manual because it was using port 5432.
