# LeadPilot AI — 90-Day Journey

## How to use this file

Each day adds one section at the bottom. Only read the newest day.
Older days stay here so you can look back, but you don't need to re-read them.

## Progress

| Day | Date | Topic | Status |
|---|---|---|---|
| 1 | 2026-12-10 | Ingestion endpoint | In progress |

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
