# Phase 5: API, jobs database and worker

An HTTP API over the same code the CLIs use, plus a worker that runs ingestion jobs. Design: [db-design.md](db-design.md) and [ADR 0025](adr/0025-sqlite-keys-jobs-yaml-tenants.md). All CLIs still work with the API stopped.

## Setup

From the project root, in PowerShell:

```powershell
uv sync --project backend --locked --extra api --extra voice --inexact
.\backend\.venv\Scripts\Activate.ps1
python -m playwright install chromium
docker compose up -d qdrant
```

`playwright install` downloads the browser the crawler uses. Run it again after a Playwright upgrade.

In `.env`, set `OPENAI_API_KEY` for chat, `DEEPGRAM_API_KEY` for voice, and `ADMIN_API_KEY` for tenant creation. Generate an admin key with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Run

Use two terminals:

```powershell
python -m voicerag.api      # http://127.0.0.1:8000, interactive docs at /docs
python -m voicerag.worker   # add --once to run a single queued job and exit
```

Give an existing tenant a key, or revoke one:

```powershell
python -m voicerag.api.keys create --tenant zerodha
python -m voicerag.api.keys revoke --key-id <id>
```

The key is shown once. Only its hash is stored.

`max_pages` caps each seed URL, not the whole job. A tenant with two seeds and `max_pages: 5` can crawl up to 10 pages.

**Do not queue a job for `zerodha` unless you mean to replace its content.** Each ingest replaces all of that tenant's vectors, so a small `max_pages` job removes most of them.

Limits are in `backend/config/api.yaml` (requests per minute, idle chat timeout, open chats, voice calls). The worker poll interval is in `backend/config/worker.yaml`.

## Sample requests

```powershell
$base = "http://127.0.0.1:8000/v1"
$admin = @{ Authorization = "Bearer <ADMIN_API_KEY>" }

$tenant = Invoke-RestMethod "$base/tenants" -Method Post -Headers $admin -ContentType "application/json" -Body (@{
    tenant_id       = "uvdocs"
    display_name    = "uv"
    site_url        = "https://docs.astral.sh/uv/"
    company_summary = "uv is a Python package and project manager made by Astral."
    policy_lines    = @("If the website text does not cover the question, say you do not know.")
} | ConvertTo-Json)
$auth = @{ Authorization = "Bearer $($tenant.api_key)" }

Invoke-RestMethod "$base/sources" -Method Post -Headers $auth -ContentType "application/json" -Body '{"url": "https://docs.astral.sh/uv/getting-started/installation/"}'

$job = Invoke-RestMethod "$base/ingestions" -Method Post -Headers $auth -ContentType "application/json" -Body '{"max_pages": 5}'
Invoke-RestMethod "$base/ingestions/$($job.id)" -Headers $auth

Invoke-RestMethod "$base/health"
```

Chat streams server-sent events, so use `curl.exe` to see them arrive:

```powershell
'{"message": "How do I install uv?"}' | curl.exe -N "$base/chat" -H "Authorization: Bearer $($tenant.api_key)" -H "Content-Type: application/json" --data-binary "@-"
```

```text
event: status
data: {"conversation_id":"<id>","status":"working"}

event: answer
data: {"conversation_id":"<id>","turn_id":"...","reply":"...","outcome":"answered"}
```

Send the returned `conversation_id` with the next message to ask a follow-up.

Errors have one shape:

```json
{
  "error": {
    "code": "job_active",
    "message": "A job is already queued or running."
  }
}
```

## Path of a request

**Every route.** `api/main.py` builds the app. `api/auth.py` turns the bearer key into a tenant and applies the rate limit. Bodies are parsed by the models in `api/schemas.py`, which reject unknown fields. `api/errors.py` shapes failures.

**Tenant and source.** `api/routes/tenants.py` calls `create_tenant_config()` or `add_tenant_source()` in `core/config.py`. The YAML is validated as a `TenantConfig`, written to a temporary file and swapped in.

**Ingestion.** `api/routes/ingestions.py` inserts a `queued` row through `infra/database.py`. `worker/jobs.py` claims it, calls the same `crawl_and_ingest()` as the CLI, writes files to `data/<tenant>/jobs/<job_id>/` and records the counts or a short error. Full errors are in the worker log.

**Chat.** `api/routes/chat.py` claims a conversation from `ChatStore` in `api/chat.py`, keyed by tenant and id. `Conversation.respond()` runs the Phase 4 agent. The reply is added to history only after the server has taken the answer.

**Voice.** `api/routes/voice.py` calls `VoiceCalls` in `api/voice.py`. It answers the SDP offer with Pipecat's `SmallWebRTCRequestHandler`, records which tenant owns the `pc_id` and starts `run_call()` in the background.

## Behaviour to know

- Open chats and calls live in the API process. A restart forgets them. Run one API process and one worker.
- New tenant settings and sources apply to new conversations. Open conversations keep the settings they started with.
- Adding a source rewrites the tenant YAML, so hand-written comments in it are lost.
- Replies are cleaned for speech, which removes URLs. This also applies to text chat, so a command that contains a URL arrives incomplete.
- A browser must not hold a tenant key. Phase 6 will proxy voice signalling through Next.js. Until then the widget keeps using `python -m voicerag.voice`.
- `--purge` and `--purge-only` remove only the named tenant's files and points.

## Tests

```powershell
python -m unittest discover -s backend/tests -t backend
python -m unittest discover -s evals/tests -t .
```

The Phase 5 tests use temporary config folders, a temporary SQLite file, in-memory Qdrant and fake models. `test_chat_ui` needs the local Qdrant with Zerodha data.

## Checked on 2027-01-01

- 140 backend tests and 47 eval unit tests passed. No formal evals were run.
- A new test tenant went through create, add source, a `max_pages: 5` job (8 pages, 92 points), one question and one follow-up.
- The ingestion CLI ran for that tenant with the API stopped.
- Zerodha kept 1011 points and the same crawl file hash. The test tenant was then removed.
- The voice route returned a valid SDP answer in a test. A spoken call through it is checked in Phase 6.
