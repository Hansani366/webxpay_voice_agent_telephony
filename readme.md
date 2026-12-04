# WebxPay English Voice AI Agent

A LiveKit voice agent that answers the WebxPay support line in English for the
Hutch unified communication demo. It follows the WebxPay AI Voicebot Script in
`docs/webxpay_english_voice_ai_requirement.pdf`.

## What the caller can do

| Intent | What the agent does |
| --- | --- |
| Merchant support | Verifies the caller by Merchant ID or registered mobile number |
| Settlement status | Looks up a settlement by invoice reference or date; transfers to the settlement team if not found |
| Transaction status | Looks up a payment by transaction reference, customer payment reference or order ID |
| Refund status | Looks up a refund by transaction or refund reference |
| Sales enquiry / onboarding | Explains onboarding and records a sales lead |
| Technical support | Searches the WebxPay knowledge base; opens a ticket and transfers if the problem persists |
| General questions | Answers from the platform's company info (products, payment methods, contact details, security) |
| Pricing | Records a pricing lead for a customised quotation (never quotes rates) |
| Working hours | Explains support hours; checks `is_office_open` on request; offers a support request |
| Human agent | Checks office hours, saves a conversation summary as a case, then transfers the call. If the office is closed, it creates a callback request instead |
| Silence | Asks "Are you still there?" after `SILENCE_TIMEOUT_S`, ends the call after a second silence |

Settlement, transaction and refund details are given only after verification,
and only for the verified merchant's own records.

## Local run

```bash
uv venv --python 3.11
source .venv/bin/activate
uv sync
uv run python -m webxpay_agent download-files   # Silero VAD + turn-detector models
uv run python -m webxpay_agent dev              # or: start
```

Copy `sample.env` to `.env` first, and put the Vertex AI service account JSON
at `vertex_ai_service_account_key.json`.

## Demo records

| What | Value |
| --- | --- |
| Merchant ID | `WX10231` (Ceylon Craft Store), mobile `077 123 4567` |
| Settlement | `INV-2026-0612`, or the date 12 June: LKR 245,860, processed 10:18 AM |
| Transaction | `TXN78241` or customer ref `PAY99120`: successful, 2:43 PM today |
| Refund | Verify as `WX10405` (mobile `071 234 5678`), then `TXN55190`: processed |
| Suspended merchant | `WX11046` |
| Technical issue | "I get a 401 error, invalid API key" |

## Files

| File | Purpose |
| --- | --- |
| `src/webxpay_agent/main.py` | Worker entrypoint: call setup, Gemini Live session, silence watchdog |
| `src/webxpay_agent/agent.py` | `WebxPayAgent`, its local tools, and per-call state |
| `src/webxpay_agent/prompts.py` | The script as system-prompt sections, plus the greeting and silence lines |
| `src/webxpay_agent/client.py` | WebxPay Platform API client (`/api/agent/*`). All agent data comes from this API |
| `src/webxpay_agent/pbx.py` | PBX MCP server: office hours and call transfers |
| `src/webxpay_agent/tracing.py` | Langfuse tracing over OpenTelemetry |
| `src/webxpay_agent/config.py` | All settings from `.env` |
| `docs/` | The requirement PDF, the deployment guide and the Postman collections |

## Platform details

- LiveKit: `wss://aikit.hutch.cybergate.lk`
- PBX MCP server: `https://hutch.cybergate.lk:9443/ucp/v2/mcp` (`is_office_open`, `transfer_call`). Today `is_office_open` says the office is closed (no hours configured), so the agent creates callback requests instead of transferring until office hours are set on the PBX
- WebxPay Platform API: `https://platform-webxpay.cyber.lk` (agent service account)
- Langfuse: `http://dialog-ai-connect-cluster.cyber.lk:3000`
- Deploy folder on the host: `/opt/voice-ai-agents/hutch_webxpay_final_english_ai_agent`

| Agent name (dispatch rule) | Transfer extension |
| --- | --- |
| `hutch-webxpay-final-english-ai-agent` | `TRANSFER_EXTENSION` (default `923`) |

The `logs/` folder on the host receives fallback writes when the API is down.
The container runs as UID 10001, so that folder must be writable by it.

## Code checks and dependency updates

- **Pre-commit hooks** run on every `git commit` ([.pre-commit-config.yaml](.pre-commit-config.yaml)). They check file hygiene and YAML/JSON/TOML files. gitleaks stops secrets such as API keys and passwords. Ruff checks the Python code ([ruff.toml](ruff.toml)).
  - Set them up once after you clone: `uvx pre-commit install`
  - Check every file: `uvx pre-commit run --all-files`
- **Dependabot** opens a pull request (GitHub) or a merge request (GitLab) when a dependency has an update or a security fix. Minor and patch updates come in one request a week.
  - GitHub: [.github/dependabot.yml](.github/dependabot.yml). GitHub runs it by itself.
  - GitLab: [.gitlab/dependabot.yml](.gitlab/dependabot.yml) and the jobs in [.gitlab/dependabot-ci.yml](.gitlab/dependabot-ci.yml). The comments at the top of the jobs file list the token and the weekly pipeline schedule to set up.
  - Keep the two files in step when you add a package folder or a Dockerfile.

## Deployment

There is no CI/CD. The agent runs as its own Docker container on the
self-hosted LiveKit server and is deployed by hand. The full steps are in
[docs/deployment_guide.md](docs/deployment_guide.md):

1. **Code**: push to `main`.
2. **Deploy the agent** on the LiveKit server (commands below).
3. **LiveKit SIP service**: running, with SIP (5060) and RTP ports open to the Hutch PBX.
4. **LiveKit inbound trunk and dispatch rule**: the dispatch rule's `agentName` must be `hutch-webxpay-final-english-ai-agent`.
5. **Hutch MPBX SIP user**: sends calls to LiveKit's SIP address.
6. **Hutch MPBX call flow and number**: routes the WebxPay number to that SIP user. Set the transfer extension, office hours and the MCP API key.
7. **Test**: call the number.

### Deploy the agent (step 2)

```bash
sudo ss -ltnp | grep 8021                  # no output = port free
sudo mkdir -p /opt/voice-ai-agents && cd /opt/voice-ai-agents
sudo git clone https://github.com/ChanakaDev/Pra_internship_webxpay_voice_ai.git hutch_webxpay_final_english_ai_agent
sudo chown -R $USER: hutch_webxpay_final_english_ai_agent && cd hutch_webxpay_final_english_ai_agent
cp sample.env .env                         # then fill in the real values
# copy the Vertex AI key here as vertex_ai_service_account_key.json
mkdir -p logs && sudo chown 10001 logs vertex_ai_service_account_key.json
docker compose up -d --build
docker compose logs -f                     # look for "registered worker"
```

If the folder already has a `.env` or key file, move them out first: git
cannot clone into a folder that is not empty.

To update: `git pull && docker compose up -d --build`.

Before you turn on `GEMINI_PROACTIVE_AUDIO` or `GEMINI_AFFECTIVE_DIALOG`, check that the model accepts them:
`docker exec hutch-webxpay-final-english-ai-agent uv run python -m webxpay_agent.check_live`
