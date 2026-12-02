# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A LiveKit Agents voice AI worker ("Cyra") that answers inbound SIP phone calls for Cybergate Services / Cyber Academy in Sinhala, Tamil, or English. Calls arrive from the Hutch/Dialog cloud PBX over SIP trunks into a self-hosted LiveKit server; a LiveKit dispatch rule routes them to this worker by its `agent_name` (`hutch-mpbx-cybergate-support-agent-demo`, set at the top of `agent.py`). The README's table maps agent names to SIP URIs and PBX extensions.

## Commands

```bash
uv venv --python 3.11
source .venv/bin/activate
uv sync
uv run agent.py download-files   # pre-fetch Silero VAD / turn-detector models
uv run agent.py start            # production-mode worker (what the Docker image runs)
uv run agent.py dev              # LiveKit CLI dev mode with hot reload
```

There is no test suite or linter configured; the CI `test` stage is a placeholder `echo`.

All configuration comes from `.env` (copy `sample.env`): agent name, Gemini model/voice/temperature, GCP project/location, embedding model, RAG `top_k`, keys and URLs. Keep tunables there rather than hard-coding them; `agent.py` and `rag_config_deploy.py` read them with `os.getenv` defaults. Any new variable must also be added to `sample.env` and the CI `ENV_CONTENT` variable. `GOOGLE_APPLICATION_CREDENTIALS` must point to a Vertex AI service account JSON (`vertex_ai_service_account_key.json`, gitignored).

## Architecture

- **`agent.py`** — the whole runtime. `entrypoint()`:
  1. Connects to the room and reads SIP participant attributes (`sip.callID`, `sip.callIDFull`, `sip.p_cid`).
  2. Creates an `mcp.MCPServerHTTP` client to the PBX's MCP server (`MCP_SERVER_URL`), passing `p_cid` as the `call_id` header plus `X-API-Key`. The call-control tools (`is_office_open`, `lookup_contact`, `check_user_availability`, `transfer_call`, `hangup_call`) are **served by the PBX MCP server, not defined in this repo** — `call_id` is how the PBX knows which live call to transfer/hang up.
  3. Starts an `AgentSession` with `google.realtime.RealtimeModel` (Gemini Live, default `gemini-3.8-live`) via **Vertex AI**, Silero VAD, the local multilingual turn detector, and LiveKit BVC noise cancellation, then triggers the opening greeting. With 3.8 models the plugin makes tool calls **non-blocking** by default (the model may keep talking while a tool runs).
- **`cybergate_support_system_prompt_with_rag.py`** — the system prompt as separate string sections (`persona`, `office_hours`, `conversational_rules_with_tool_calls`, `available_tools`, …) that `agent.py` imports and joins. Behavior changes (greeting, transfer extension `923`, hangup flow) are mostly edits here. The `available_tools` section must stay in sync with what the MCP server actually exposes.
- **`retrieval_tool_deploy.py` / `rag_config_deploy.py`** — Pinecone + Gemini-embedding retrieval (LangChain). `agent.py` exposes it to the model as the local `search_knowledge_base` function tool (alongside the MCP tools); the blocking Pinecone call runs via `asyncio.to_thread` so it doesn't stall the audio loop. The `namespace` argument is a `Literal` of the Pinecone namespaces (`cybergate`, `cyber_academy`) — adding a namespace means updating that `Literal`, the `pinecone_namespace_mapping` prompt section, and the index itself. `RAGConfig` is built at import, so `PINECONE_API_KEY`, `PINECONE_INDEX`, and `GOOGLE_API_KEY` must be set or the worker fails to start.

## Dependencies

`pyproject.toml` + `uv.lock` are the only dependency sources (Docker uses `uv sync --locked`); change deps with `uv add`/`uv lock`. Python ≥3.11 (local 3.11, Docker 3.13; 3.14 fails — `livekit-blingfire` has no wheel). LiveKit Agents is 1.9.x; `gemini-3.8-live` requires `livekit-plugins-google` ≥1.8.5. `turn_detection=` and `room_input_options=` are deprecated in 1.9 (still work until 2.0); the replacement `livekit.agents.inference.TurnDetector` may assume LiveKit Cloud, and this deployment is self-hosted.

## Deployment

GitLab CI (`.gitlab-ci.yml`): builds the Docker image tagged with the short commit SHA, pushes to the private Harbor registry, then SSHes to the host, writes `.env` and the service-account JSON from CI variables (`ENV_CONTENT`, `SERVICE_JSON_CONTENT`), and runs `docker compose up -d --force-recreate` (host networking). Image/container names and `ai_agent_name` in `agent.py` share the same identifier — change them together when cloning this repo for a new agent.
