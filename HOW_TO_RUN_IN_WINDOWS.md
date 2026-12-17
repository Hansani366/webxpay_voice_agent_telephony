# How to Run on Windows

This guide runs the WebxPay voice AI agent on a Windows 10 or Windows 11 computer. Run every command in **PowerShell** from the repo root.

The agent is a LiveKit worker. It has no web page. It connects to the LiveKit server, waits for phone calls and answers them with Gemini Live.

> **Warning: keep your local agent away from real calls.**
> `dev` and `start` register with the real LiveKit server under `AI_AGENT_NAME`. If your computer uses the server's name (`hutch-webxpay-final-english-ai-agent`), real WebxPay callers can reach your computer. Always set your own name in `.env`.

## 1. Install the tools

| Tool | Install command |
| --- | --- |
| Git | `winget install Git.Git` |
| uv | `winget install astral-sh.uv` |

uv installs Python 3.11 for you in step 3. Do not use Python 3.14: a package has no build for it.

Close PowerShell and open it again after the installs. Then get the code:

```powershell
git clone <repository URL> webxpay_voice_agent_telephony
cd webxpay_voice_agent_telephony
```

Docker is not used on Windows: `docker-compose.yml` uses host networking, which is for the Linux server.

## 2. Make the .env

```powershell
Copy-Item sample.env .env
notepad .env
```

| Setting | Local value |
| --- | --- |
| `AI_AGENT_NAME` | Remove the `#` and set your own name, for example `webxpay-local-<your name>` |
| `PORT` | Any free port, for example `8021` |
| `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | The team's LiveKit server. Ask the team for the key and secret. |
| `VERTEX_PROJECT`, `VERTEX_LOCATION` | The Vertex AI project |
| `WEBXPAY_API_URL`, `WEBXPAY_API_EMAIL`, `WEBXPAY_API_PASSWORD` | Required. The worker does not start without them. |
| `MCP_SERVER_URL`, `MCP_API_KEY` | Leave empty to turn off office hours and call transfers |
| `LANGFUSE_*` | Leave the three values empty (`""`) to turn off tracing |

Put the Vertex AI service account key at the repo root as `vertex_ai_service_account_key.json`. Never commit the key or `.env`.

## 3. Install and run

```powershell
uv venv --python 3.11
.\.venv\Scripts\Activate.ps1
uv sync
uv run python -m webxpay_agent download-files      # once: the voice activity and turn detector models
uv run python -m webxpay_agent.check_live          # checks that Gemini Live accepts the settings
uv run python -m webxpay_agent dev
```

Wait for `registered worker`. Stop it with `Ctrl+C`. If Windows Firewall asks, allow access on **private** networks.

Next time you only need `.\.venv\Scripts\Activate.ps1` and the `dev` line.

## 4. Talk to the agent

**In the terminal.** LiveKit Agents has a console mode that uses your microphone and speakers:

```powershell
uv run python -m webxpay_agent console
```

The phone tools (office hours, transfer, hang up) need a real call, so they do not work in console mode. If console mode fails, use a test call.

**With a test call.** Calls reach your agent only when a LiveKit dispatch rule has `agentName` equal to your `AI_AGENT_NAME`. Make a test trunk and rule with your own name and a test number. The steps are in [docs/deployment_guide.md](docs/deployment_guide.md) and [sip_trunk/README.md](sip_trunk/README.md). Never change the rule of the live number.

## 5. Run the checks

```powershell
uvx pre-commit run --all-files
```

## 6. Problems and fixes

| Problem | Fix |
| --- | --- |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. Then open PowerShell again. |
| The worker stops at start with a WebxPay error | Set `WEBXPAY_API_URL`, `WEBXPAY_API_EMAIL` and `WEBXPAY_API_PASSWORD` in `.env`. |
| A Google credentials error | The key file must be at the repo root as `vertex_ai_service_account_key.json`. Run the commands from the repo root. |
| `address already in use` | Change `PORT` in `.env`. |
| No call reaches the agent | The dispatch rule's `agentName` must equal your `AI_AGENT_NAME`. A trunk alone is not enough. |
