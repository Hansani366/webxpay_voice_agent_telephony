# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A LiveKit Agents voice AI worker, the "WebxPay Virtual Assistant", that answers inbound SIP calls for WebxPay (a payment gateway) in **English only**. It implements the script in `docs/webxpay_english_voice_ai_requirement.pdf`. Calls arrive from the Hutch cloud PBX over SIP into a self-hosted LiveKit server (`wss://aikit.hutch.cybergate.lk`); a dispatch rule routes them to this worker by `agent_name` (`AI_AGENT_NAME`, default `hutch-webxpay-english-ai-agent`).

## Commands

```bash
uv venv --python 3.11
source .venv/bin/activate
uv sync
uv run python -m webxpay_agent download-files   # pre-fetch Silero VAD / turn-detector models
uv run python -m webxpay_agent start            # production-mode worker (what the Docker image runs)
uv run python -m webxpay_agent dev              # dev mode (no hot reload: LiveKit 1.9 moved that to `lk agent dev`)
```

Run these from the project root: `.env`, `GOOGLE_APPLICATION_CREDENTIALS=./...` and `logs/` are all relative to the working directory (`/app` in Docker). The code is an installable package in `src/webxpay_agent/` (hatchling; `uv sync` installs it editable). `dev` and `start` connect to the real LiveKit server and register under `AI_AGENT_NAME`, so a local worker can receive real calls.

There is no test suite or linter; the CI `test` stage is a placeholder `echo`. Testing is done by placing a real call. The demo records (merchant `WX10231` / mobile `077 123 4567`, settlement `INV-2026-0612`, transaction `TXN78241`, refund `TXN55190` under `WX10405`, suspended merchant `WX11046`) are listed in `readme.md`. `docs/postman/` has collections for the WebxPay Platform API and the raw PBX MCP HTTP calls. Use them to check an endpoint without making a call.

All configuration comes from `.env` (copy `sample.env`). Every setting is read once in `config.py` (with its default); any new variable must also be added to `sample.env` and the CI `ENV_CONTENT` variable. The production `.env` uses `VERTEX_PROJECT`/`VERTEX_LOCATION` (not `GOOGLE_CLOUD_*`) and quoted `LANGFUSE_*` values — `config.env()` strips quotes. `GOOGLE_APPLICATION_CREDENTIALS` must point to a Vertex AI service account JSON (gitignored).

## Architecture

All code is in `src/webxpay_agent/`: `main.py` (worker + `entrypoint`), `agent.py` (`WebxPayAgent` tools + `CallState`), `pbx.py`, `client.py`, `prompts.py`, `tracing.py`, `config.py`.

- **`main.py`** — the runtime. `entrypoint()` waits for the SIP participant, reads `sip.callID` / `sip.phoneNumber` / `sip.p_cid`, sets up Langfuse tracing (OTLP to `LANGFUSE_BASE_URL/api/public/otel`), starts the `WebxPayClient`, connects the PBX MCP server (`call_id: p_cid` header + `X-API-Key`), and starts an `AgentSession` with Gemini Live via Vertex AI, Silero VAD, the multilingual turn detector, and BVCTelephony noise cancellation. `WebxPayAgent` holds the local tools; per-call state (verified merchant, cases opened, ending reason) lives in `CallState`. A shutdown callback posts the call record. The silence watchdog uses `user_away_timeout` + `user_state_changed`: first "away" re-prompts and calls `session.reset_away_timer()`, second says goodbye and deletes the room (which hangs up the SIP leg).
- **PBX MCP server** (`pbx.py`): the Hutch server lists some tools **twice**, and LiveKit raises `duplicate function name` on duplicates, so `_list_raw_tools` keeps the first copy of each. Only `is_office_open` is given to the model (`allowed_tools`). Transfers do not go through the model: `prepare_handoff` checks `is_office_open` (closed → creates a callback case, no transfer) and saves the summary as a case; then `transfer_to_team` waits for the hold line and calls the PBX `transfer_call` via `PbxMCPServer.call_tool()`. Its parameter is literally **`destination number`** (with a space). Extensions come from `TRANSFER_EXTENSION[_TEAM]`. At present the PBX has no office hours set, so `is_office_open` always says closed and every handoff becomes a callback case. This is expected, not a bug. Hang-up is `end_call` → `ctx.delete_room()`, not the PBX `hangup_call`.
- **`prompts.py`** — the script as prompt sections joined by `build_system_prompt()`, plus the fixed greeting and silence lines. Wording per intent and the end-of-call line are here. Keep `available_tools` in sync with `WebxPayAgent` and the MCP server.
- **`client.py`** — WebxPay Platform API client. Agent service account: `POST /api/auth/login` → bearer token; reads `GET /api/agent/snapshot/{merchants,kb,info}` (cached 60s) and `POST /api/agent/lookup/{merchant,settlement,transaction,refund,chargeback,case}` (bodies: `merchant_id` or `mobile`; `invoice_ref`; `ref`); writes `POST /api/agent/{cases,leads,calls}` (`cases`/`leads` need an `idempotency_key`; `case_ref` is generated client-side). The API is the only data source (there is no mock data): `WEBXPAY_API_URL`, `WEBXPAY_API_EMAIL` and `WEBXPAY_API_PASSWORD` are required, and `main.py` builds a `WebxPayClient()` at import so the worker fails at start if they are missing. A failed read raises `WebxPayUnavailable`; the `@api_guard` decorator on read tools turns it into an "unavailable" answer so the model does not guess. A failed write is saved to `logs/*.jsonl` (`LOCAL_RECORDS_DIR`). Snapshots keep the last good copy if a refresh fails.
- **Important:** the platform's lookups are **not scoped by `merchant_id`** — they return any merchant's record. `WebxPayClient.lookup(..., owner_merchant_id=...)` enforces ownership; every account-data tool must pass it.
- `search_knowledge_base` searches two platform snapshots together: `kb` (technical issues) and `info` (company, products, payment methods, contact details). Articles have `keywords` + `answer_speech` and are matched by keyword score in `search_articles()`. There is no vector store.

## Dependencies

`pyproject.toml` + `uv.lock` are the only dependency sources (Docker uses `uv sync --locked`); change deps with `uv add`/`uv remove`. Python ≥3.11 (local 3.11, Docker 3.13; 3.14 fails — `livekit-blingfire` has no wheel). LiveKit Agents 1.9.x; `gemini-3.8-live` needs `livekit-plugins-google` ≥1.8.5. With 3.8 models tool calls are non-blocking by default. `turn_detection=` is deprecated in 1.9 (works until 2.0); the replacement may assume LiveKit Cloud, and this deployment is self-hosted.

## Deployment

GitLab CI (`.gitlab-ci.yml`) builds the image tagged with the short commit SHA, pushes to Harbor, then SSHes to the host, writes `.env` and the service-account JSON from CI variables (`ENV_CONTENT`, `SERVICE_JSON_CONTENT`) into `/opt/voice-ai-agents/hutch_webxpay_english_ai_agent`, and runs `docker compose up -d --force-recreate` (host networking, so `PORT` must be unique per agent on the host; `config.py` defaults to 8081, `sample.env` uses 8021). `.dockerignore` keeps `.env` and the service-account JSON out of the image; they are supplied at run time by `docker-compose.yml`. Because `main.py` builds the `WebxPayClient` at import, the Dockerfile's `download-files` step passes placeholder `WEBXPAY_*` values — keep them, or the build fails. The container runs as UID 10001, so the host `logs/` folder must be writable by that user, or fallback writes are lost. Image/container names, the Harbor project, and `AI_AGENT_NAME` share the identifier `hutch-webxpay-english-ai-agent` — change them together.
