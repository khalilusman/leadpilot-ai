# LeadPilot AI — 90-Day Journey

## How to use this file

Each day adds one section at the bottom. Only read the newest day.
Older days stay here so you can look back, but you don't need to re-read them.

## Progress

| Day | Date | Topic | Status |
|---|---|---|---|
| 1 | 2026-12-10 | Ingestion endpoint | Done |
| 2 | 2026-12-11 | Layered structure | In progress |

---

## Day 1 — Saving an enquiry safely

### The business problem

Businesses lose customers when enquiries are lost, duplicated or answered slowly.
A lost enquiry is a lost sale. A duplicate one means two staff reply, which looks careless.
Today's goal: an API that saves every enquiry exactly once, even if the customer's request is sent twice.
(API = a web address that other programs send data to, instead of a person clicking a page.)

### How main.py is organised

| Lines | Section | What it does |
|---|---|---|
| 1–14 | Imports | Loads the tools the file uses (FastAPI, Pydantic, SQLAlchemy). |
| 16–21 | Database connection | Says where PostgreSQL lives and creates a "session factory" that opens conversations with it. |
| 24–52 | Models (tables) | `Enquiry` and `ProcessingJob` describe the two database tables and their columns. |
| 55–74 | Schemas (validation and response shapes) | `EnquiryInput` says what a valid incoming enquiry looks like; `EnquiryCreated` and `EnquiryStatus` say what we send back. |
| 77–83 | Startup | When the app starts, it creates the tables if they don't exist yet, then creates the app itself. |
| 86–88 | `payload_hash` | Turns an enquiry into a short fingerprint, so two requests can be compared quickly. |
| 91–128 | POST route | Receives a new enquiry and saves it exactly once. |
| 131–139 | GET route | Looks up one enquiry by its id and returns its status. |

Words used above:
- **Model**: a Python class that matches a database table. One object = one row.
- **Schema**: a Python class that describes the shape of data coming in or going out over the web.
- **Route**: one web address plus a method (POST = send data, GET = read data) and the function that handles it.

### What happens when a request arrives

The POST route has three possible paths:

| Path | Situation | What gets saved | Response |
|---|---|---|---|
| A | New Idempotency-Key | Enquiry + processing job, together | 202 with a new `enquiry_id` |
| B | Same key, same body (a retry) | Nothing new | 202 with the original `enquiry_id` |
| C | Same key, different body | Nothing | 409 Conflict |

**What is Idempotency-Key, and why do clients send it?**
"Idempotent" means "doing it twice has the same effect as doing it once".
The client (the website form, or another program) makes up a random id (a UUID) for each enquiry and sends it in a header called `Idempotency-Key`.
If the network is slow and the client sends the same enquiry again, it reuses the same key.
The server sees the key it already knows and says "I already have this one", instead of saving a copy.
Without the key, the server can't tell "a retry" apart from "a new enquiry that happens to look the same".

**Why `unique=True` on `idempotency_key` is the most important line in the file (line 37)**
It tells PostgreSQL: "never allow two rows with the same key".
The database enforces this itself, for every request, from every server, at the same moment.
Python code can have bugs or race each other. The database rule cannot be skipped.
Every other part of the "exactly once" promise depends on this one rule.

**Why the enquiry and the processing job are saved in one transaction**
A transaction is a group of database changes that succeed together or fail together. Both or neither.
`SessionLocal.begin()` (line 99) starts one. When the `with` block ends normally, everything is saved (committed). If an error happens, everything is undone (rolled back).
Imagine they were saved separately and the server crashed in between. You would have an enquiry with no job. Nobody would ever process it. The customer would wait forever, and nothing would tell you.
One transaction makes that impossible.

**Why the code inserts first and checks afterwards**
The obvious approach is: "check if the key exists; if not, insert".
But imagine two identical requests arriving at the same moment:
1. Request 1 checks: key not found.
2. Request 2 checks: key not found.
3. Request 1 inserts.
4. Request 2 inserts. Duplicate!

The gap between "check" and "insert" is the problem. This is called a **race condition** (two things racing, and the result depends on who wins).
So the code skips the check and just tries to insert (line 101–112), with `ON CONFLICT DO NOTHING`.
The database decides, in one step, who wins. The winner gets its new id back. The loser gets nothing back (`None`), and only then looks up the existing row (line 119–123) to decide between path B and path C.

**Why validation errors (422) happen before the function runs**
FastAPI reads the function's parameters: `enquiry: EnquiryInput` and the `Idempotency-Key` header typed as `uuid.UUID`.
Before calling the function, it checks the incoming data against them using Pydantic (a library that checks data shapes).
If the email is invalid, the message is too short, or the key is not a valid UUID, FastAPI stops right there and returns **422 Unprocessable Entity** with a list of what was wrong.
So the code inside `create_enquiry` only ever sees clean, valid data. It never touches the database for bad input.
Note: Pydantic also tidies data here. For example, `strip_whitespace=True` turns `"  Ali  "` into `"Ali"` before the function runs.

### Two setup surprises today (real-world lessons)

1. **Port 5432 was taken.** Your PC already ran its own PostgreSQL 16, so Docker's database couldn't use that port.
   A port is like a door number on your computer, and only one program can use each door.
   Fix: the Windows PostgreSQL service was stopped and set to "Manual" (it won't start on boot).
2. **Windows blocked the database driver.** Smart App Control (a Windows security feature) refused to load psycopg's DLL files.
   A driver is the piece of code that lets Python talk to PostgreSQL.
   Fix: the app now runs inside a Linux container (a small, isolated Linux computer run by Docker), next to the database container.
   `main.py` is unchanged. Only `DATABASE_URL` is different: it says `db` instead of `localhost`, because inside Docker's network the database is reachable by its service name.
   Lesson: "works on my machine" depends on the machine. Containers make the machine the same everywhere.

How to start and stop everything: see the "Run the app in Docker" part of [README.md](README.md).

### Your tasks today

1. **Baseline.** Answer the questions in [docs/day-00-baseline.md](docs/day-00-baseline.md). No AI. "I don't know" is OK. This is your starting point to compare against on Day 90.

2. **Test it yourself.** Open http://localhost:8000/docs and run the 9 scenarios below.
   Write your prediction BEFORE running each one. Then write what actually happened.
   Use this body (change only what the scenario says):
   ```json
   {"source":"website","customer_name":"Ali","customer_email":"ali@example.com","subject":"Pricing","message":"I would like to know your monthly pricing plans."}
   ```
   Tip: get random UUIDs for keys at https://www.uuidgenerator.net/ or run `python -c "import uuid; print(uuid.uuid4())"`.

   | # | Scenario | My prediction | Actual |
   |---|---|---|---|
   | 1 | New Idempotency-Key | | |
   | 2 | Exact same request again (same key, same body) | | |
   | 3 | Same key, different message | | |
   | 4 | Same key, customer_name `"  Ali  "` (spaces around it) | | |
   | 5 | No Idempotency-Key header | | |
   | 6 | Idempotency-Key `abc` | | |
   | 7 | Message `"hi"` with a new key | | |
   | 8 | GET the id from step 1; then GET a random UUID | | |
   | 9 | Count rows in `enquiries` and `processing_jobs` | | |

   For #9, run: `docker compose exec db psql -U leadpilot -c "select count(*) from enquiries; select count(*) from processing_jobs;"`

3. **Explain it.** Answer the 5 questions in [docs/learning-log.md](docs/learning-log.md) in your own words.

---

## Day 2 — Where code belongs

Today's change is a **refactor**: the code is reorganised, but nothing the outside world sees changes.
Same addresses, same request and response bodies, same status codes, same tables.
The old `main.py` is gone. Its pieces now live in the `app/` folder (a **package**: a folder of Python files that import each other).
The app now starts with `uvicorn app.main:app --reload` ("in the `app` folder, file `main.py`, the object called `app`").

### Why one file stops working

Next we add a background worker, later an AI agent and an MCP tool. They all need to create or read enquiries.
If that logic lives inside the HTTP route, each one would have to copy it.
Copies drift apart: someone fixes a bug in one and forgets the others.
In layers, the rule is written once in a service and everyone calls it.

### The layers

| Layer | Folder | Its one job | Example from our code |
|---|---|---|---|
| API | `app/api/` | Speak HTTP: read the request, call a service, turn the result or error into a response | `create_enquiry` route returns 409 when it catches `IdempotencyConflict` |
| Schemas | `app/schemas/` | Describe what the API accepts and returns | `EnquiryInput` (message must be 20–5000 characters) |
| Services | `app/services/` | Business rules: what "save an enquiry exactly once" means | `enquiry_service.create_enquiry` |
| Models | `app/models/` | Describe the database tables | `Enquiry`, `ProcessingJob` |
| DB | `app/db/` | Connect to the database and hand out sessions | `engine`, `SessionLocal`, `get_session` |
| Core | `app/core/` | Settings read from the environment | `DATABASE_URL` |

Calls only go downward (api → services → models/db), never upward. A service never imports a route.

(A **session** is one conversation with the database. You open it, run some queries, then close it.)

### The 4 placement rules

Ask in order. The first "yes" decides.

1. Does it mention HTTP (status codes, headers, `HTTPException`, URLs)? → `api/`
2. Does it describe what the API accepts or returns? → `schemas/`
3. Does it describe a database table? → `models/`
4. Is it a business rule a worker or agent would also need? → `services/`

Settings from the environment → `core/`. Connection setup → `db/`.

### Where every piece of old main.py went

Line numbers refer to the old `main.py` as it was this morning (you can see it with `git show HEAD:main.py`).

| Old piece | Old lines | New file | Why |
|---|---|---|---|
| Imports | 1–14 | Split up: each new file imports only what it uses | A file should only depend on what it needs. |
| `DATABASE_URL` | 16–19 | `app/core/config.py` | A setting from the environment → core. |
| `engine`, `SessionLocal` | 20–21 | `app/db/session.py` | Connection setup → db. |
| *(new)* `get_session()` | — | `app/db/session.py` | Connection setup. Hands each request its own session and always closes it. |
| `Base` | 24–25 | `app/db/base.py` | Database plumbing every model shares → db. |
| `Enquiry`, `ProcessingJob` | 28–52 | `app/models/enquiry.py` | They describe tables (rule 3). |
| `NonEmptyName`, `NonEmptySubject`, `EnquiryMessage` | 55–57 | `app/schemas/enquiry.py` | They describe what the API accepts (rule 2). |
| `EnquiryInput`, `EnquiryCreated`, `EnquiryStatus` | 60–74 | `app/schemas/enquiry.py` | Accepted and returned shapes (rule 2). |
| `lifespan` with `create_all` | 77–80 | `app/main.py` | App startup. Not a business rule. Migrations replace it later. |
| `app = FastAPI(...)` | 83 | `app/main.py` | Creating the app is the job of `main.py`. |
| `payload_hash` | 86–88 | `app/services/enquiry_service.py` | "Same key + same content = a retry" is a business rule (rule 4). |
| POST decorator, path, `Idempotency-Key` header | 91–95 | `app/api/v1/enquiries.py` | Paths, status code 202 and headers are HTTP (rule 1). |
| Insert-first logic + saving the job in one transaction | 96–122, 127 | `app/services/enquiry_service.py` → `create_enquiry` | The "exactly once" rule. A worker or agent needs it too (rule 4). |
| 409 logic: "hash differs" | 124 | `app/services/enquiry_service.py` raises `IdempotencyConflict` | Deciding it *is* a conflict is a business rule (rule 4). |
| 409 logic: `HTTPException(409, ...)` | 125 | `app/api/v1/enquiries.py` | Turning the conflict into status 409 is HTTP (rule 1). |
| GET decorator and path | 130–131 | `app/api/v1/enquiries.py` | HTTP (rule 1). |
| Looking up the enquiry by id | 132–133, 136–138 | `app/services/enquiry_service.py` → `get_enquiry` | Reading an enquiry is something others need too (rule 4). |
| 404 logic: "not found" | 134 | `app/services/enquiry_service.py` raises `EnquiryNotFound` | Deciding it doesn't exist is a business fact (rule 4). |
| 404 logic: `HTTPException(404, ...)` | 135 | `app/api/v1/enquiries.py` | Turning it into status 404 is HTTP (rule 1). |
| *(new)* `IdempotencyConflict`, `EnquiryNotFound` | — | `app/services/errors.py` | Business errors, in plain Python, with no HTTP. |

### Follow one POST request

1. **Request arrives.** FastAPI matches `POST /api/v1/enquiries` to `create_enquiry` in `app/api/v1/enquiries.py`. (`app/main.py` added this route with `include_router`.)
2. **Validation.** Before the route runs, FastAPI checks the body against `EnquiryInput` in `app/schemas/enquiry.py` and the `Idempotency-Key` header against `uuid.UUID`. Bad input → 422 here, and nothing else runs.
3. **Session.** FastAPI calls `get_session()` in `app/db/session.py` (because of `Depends(get_session)`). It opens a session and passes it to the route.
4. **Route.** `create_enquiry` in `app/api/v1/enquiries.py` passes the session, the enquiry and the key straight to the service. It contains no SQL.
5. **Service.** `create_enquiry` in `app/services/enquiry_service.py` computes `payload_hash`, starts a transaction with `session.begin()`, and tries the insert.
6. **Database.** PostgreSQL inserts the row, or skips it if the key already exists (the `unique=True` rule on `Enquiry.idempotency_key` in `app/models/enquiry.py`).
7. **Back in the service.**
   - New key: add the `ProcessingJob`, commit both together, return `EnquiryCreated`.
   - Same key, same hash: return the original id.
   - Same key, different hash: **raise `IdempotencyConflict`**. The transaction is rolled back.
8. **Back in the route.** If the service returned normally, the route returns that result. If it raised `IdempotencyConflict`, the route catches it and **creates the 409 here**: `HTTPException(status_code=409, detail="Key already used for a different enquiry")`.
9. **Response.** FastAPI shapes the result with `response_model=EnquiryCreated` and sends 202 (or the 409). Then `get_session()` closes the session.

A small detail: the route imports `Session` from `app/db/session.py`, not from SQLAlchemy. It only uses it as a label ("this parameter is a session"). That keeps `app/api/` free of SQLAlchemy imports.

### Two important decisions

**Why the service raises `IdempotencyConflict` instead of `HTTPException`**
`HTTPException` is a FastAPI thing. It only makes sense when there is an HTTP request.
A background worker or an AI agent has no request and no status codes.
If the service raised `HTTPException`, they would have to import FastAPI and catch a web error, which is meaningless to them.
A plain Python exception says *what happened* ("this key was already used for something else").
Each caller then decides how to show it: the route turns it into 409, a worker might log it, and an agent might tell the user.

**Why the transaction lives in the service, not in the route**
"Save the enquiry and its job together, or neither" is part of the business rule, not a web detail.
If the route opened the transaction, every other caller would have to remember to do it too. One that forgot could save an enquiry with no job.
With `session.begin()` inside the service, anyone who calls `create_enquiry` gets the both-or-neither guarantee automatically.
The route only provides a session (via `get_session`). It doesn't decide when to commit.

### Your tasks today

1. **Read.** Read this section. Then open each new file once, in the order of "Follow one POST request":
   `app/main.py` → `app/schemas/enquiry.py` → `app/db/session.py` → `app/api/v1/enquiries.py` → `app/services/enquiry_service.py` → `app/models/enquiry.py` → `app/services/errors.py` → `app/core/config.py` → `app/db/base.py`.

2. **Test it yourself.** Open http://localhost:8000/docs and run the same 9 scenarios as Day 1, using **new** keys.
   Write your prediction BEFORE each one.

   | # | Scenario | My prediction | Actual | Same as Day 1? |
   |---|---|---|---|---|
   | 1 | New Idempotency-Key | | | |
   | 2 | Exact same request again (same key, same body) | | | |
   | 3 | Same key, different message | | | |
   | 4 | Same key, customer_name `"  Ali  "` | | | |
   | 5 | No Idempotency-Key header | | | |
   | 6 | Idempotency-Key `abc` | | | |
   | 7 | Message `"hi"` with a new key | | | |
   | 8 | GET the id from step 1; then GET a random UUID | | | |
   | 9 | Count rows in `enquiries` and `processing_jobs` | | | |

   For #9: `docker compose exec db psql -U leadpilot -c "select count(*) from enquiries; select count(*) from processing_jobs;"`

3. **Explain it.** Answer the 5 Day 2 questions in [docs/learning-log.md](docs/learning-log.md) in your own words.
