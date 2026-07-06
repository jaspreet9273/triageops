# TriageOps

An agentic support-ticket triage and escalation platform: a triage agent
classifies incoming tickets, hands off to a specialist agent to draft a
response, and a hand-rolled state machine decides whether the result can
auto-resolve or needs a human. Includes a golden-dataset evaluation
harness, OpenTelemetry tracing, structured logging with PII redaction,
prompt-injection defense, and a React dashboard for demoing the pipeline
live.

See [`docs/`](./docs) for architecture, a full decision log, evaluation
methodology, and security/observability design.

## Run with Docker (recommended)

The fastest way to get the full backend running, including Postgres and
migrations, with no local Python setup:

```bash
docker compose up --build
```

This starts Postgres, runs Alembic migrations automatically, and starts the
API on `http://localhost:8000`. It expects Ollama running on your host
machine (not in the container) — pull the model first if you haven't:

```bash
ollama pull llama3.2:latest
```

`docker-compose.yml` points the API container at your host's Ollama via
`host.docker.internal`, so no extra config is needed on macOS/Windows. On
native Linux Docker, you may need to add
`--add-host=host.docker.internal:host-gateway` support or point
`OLLAMA_BASE_URL` at your host's actual LAN IP instead.

To reset the database entirely (drops all tickets and re-runs migrations
from scratch):

```bash
docker compose down -v
docker compose up --build
```

## Manual setup (for running tests/eval without containers)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Update `.env` with your Postgres connection string and Ollama model, then
run migrations and start the API directly:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

## Test

```bash
pytest tests/ -v
```

## API

- `POST /tickets` — ingest a ticket, runs triage synchronously, returns the ticket
  with its triage decision
- `GET /tickets/{ticket_id}` — fetch a ticket and its decision history
- `GET /tickets` — list all tickets
- `GET /health` — health check

## Example request

```bash
curl -X POST http://localhost:8000/tickets \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "cust_123",
    "subject": "App crashes on login",
    "body": "Every time I try to log in on iOS the app crashes immediately."
  }'
```

## Frontend

`frontend/` is a Vite + React + TypeScript dashboard for demoing the pipeline
without curl. It lets you submit a ticket and watch it move through triage,
specialist review, and final resolution/escalation in real time, with the
full reasoning from each agent visible.

Setup:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Then open the printed local URL (default `http://localhost:5173`). Make sure
the backend is running first (`docker compose up` from the project root) —
the frontend expects it at `http://localhost:8000` unless you change
`VITE_API_BASE_URL` in `frontend/.env`.

The dashboard polls every 2 seconds while a ticket is still in progress and
stops once it reaches a final state (`resolved` or `escalated`), so you can
submit a ticket and watch the triage and specialist decisions appear as they
complete, each with its own reasoning and confidence score.

## Evaluation harness

A golden dataset and scoring harness to track triage accuracy over
time, independent of the mocked unit tests.

- `eval/golden/triage_golden_set.json` — 15 labeled tickets covering all four
  categories, priority ranges, and two deliberate escalation cases (a critical
  outage and a deliberately vague ticket)
- `eval/metrics.py` — scoring logic: category exact-match, priority
  range-match, escalation exact-match (only where the golden entry specifies
  an expected value), and a placeholder-text leak check on drafted responses
- `eval/run_eval.py` — CLI harness that runs the real triage agent (against
  your configured Ollama model) over the full golden set, prints a summary,
  saves a timestamped JSON report to `eval/reports/`, and exits non-zero if
  any accuracy metric falls below threshold

Run it with Ollama up and reachable at your configured `OLLAMA_BASE_URL`:

```bash
python -m eval.run_eval
```

Adjust gating thresholds if needed:

```bash
python -m eval.run_eval --category-threshold 0.85 --priority-threshold 0.75
```

The harness runs against an isolated in-memory sqlite database, so it never
touches your Postgres data. Unlike `tests/`, this makes real LLM calls and
is meant to be run manually or on a schedule, not on every commit — use it
to check for regressions any time you change a prompt or swap models.

## Observability and security

- `app/observability/logging_config.py` — structured JSON logging. Every log
  line is a JSON object with timestamp, level, and structured fields.
  `ticket_subject`, `ticket_body`, `suggested_response`, and `reasoning` are
  automatically passed through PII redaction before being written, so emails,
  phone numbers, and credit-card-like numbers never hit the logs verbatim.
- `app/observability/tracing.py` — OpenTelemetry spans around every agent
  step (`triage_agent`, `specialist_agent`, `process_ticket`), exported to
  the console by default. Swap `ConsoleSpanExporter` for an OTLP exporter to
  point at Jaeger, Honeycomb, or any other OpenTelemetry backend.
- `app/services/llm_client.py` — logs prompt/completion token counts and
  latency for every Ollama call, straight from Ollama's own response
  metadata (`prompt_eval_count`, `eval_count`). It also sets `temperature`
  (default `0.1`, configurable via `LLM_TEMPERATURE`) on every call. Without
  this, classification tasks like triage are non-deterministic — the same
  ticket can get a different category or priority on different runs, which
  makes eval results untrustworthy from run to run. Low temperature doesn't
  make output perfectly deterministic on every model/backend, but it
  substantially reduces run-to-run variance for classification-style tasks.
- `app/security/prompt_injection.py` — every ticket's subject and body is
  scanned for common injection phrasing ("ignore previous instructions",
  role-override attempts, fake system tags) before being sent to any LLM.
  Matches are logged, not silently blocked, since a heuristic filter will
  have false positives and a real ticket shouldn't get lost over one.
  Ticket content is also wrapped in explicit `<<<...>>>` delimiters inside
  every prompt, with instructions telling the model to treat it as data,
  never as instructions.
- `app/security/response_validation.py` — shared placeholder-text detector
  (catches things like `[Your Name]` or `[ticket link]` slipping into a
  drafted response). Used by both the specialist agent, which now forces
  escalation if a response contains one, and the eval harness, which reports
  the leak rate.
- `app/services/triage_agent.py` also includes a keyword-based
  security-escalation rule, independent of the model's own confidence or
  priority call: tickets mentioning things like "unauthorized login",
  "compromised", or "account takeover" always escalate, since a security
  incident shouldn't depend on the model happening to rate it critical.
  This was added after the eval harness caught a real gap — a suspicious
  login ticket was correctly categorized but not escalated because the
  model rated it "high" rather than "critical."

None of this requires extra infrastructure to run locally — tracing prints
spans to stdout and logging writes JSON to stdout, both visible via
`docker compose logs api`.

## Features

- Multi-agent pipeline: triage agent classifies category, priority, and
  sentiment; specialist agents (technical, billing, account, general) draft
  responses; a hand-rolled state machine decides escalation at each step
- Circuit breaker and retry logic around every LLM call
- Alembic-managed Postgres schema
- Golden-dataset evaluation harness with exact-match scoring,
  placeholder-leak detection, and threshold-based gating
- OpenTelemetry tracing, structured JSON logging with PII redaction, and
  prompt-injection defense
- React/TypeScript dashboard for submitting tickets and watching them move
  through the pipeline live
