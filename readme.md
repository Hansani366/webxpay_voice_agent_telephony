# WebxPay English Voice AI Agent

A LiveKit voice agent that answers the WebxPay support line in English for the
Hutch unified communication demo. It follows the WebxPay AI Voicebot Script in
`webxpay_english_voice_ai_requirement.pdf`.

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
uv run agent.py download-files   # Silero VAD + turn-detector models
uv run agent.py dev              # or: uv run agent.py start
```

Copy `sample.env` to `.env` first, and put the Vertex AI service account JSON
at `vertex_ai_service_account_key.json`.

Check the mock data against the live platform (read-only):

```bash
uv run parity_check.py
```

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
| `agent.py` | Worker entrypoint, local tools, silence watchdog, Langfuse tracing |
| `webxpay_system_prompt.py` | The script as system-prompt sections |
| `webxpay_client.py` | WebxPay Platform API client (`/api/agent/*`) with mock fallback |
| `data/*.json` | Mock data used when `WEBXPAY_API_URL` is unset, mode is `off`/`shadow`, or the API fails |
| `parity_check.py` | Compares `data/` with the live API |

## Platform details

- LiveKit: `wss://aikit.hutch.cybergate.lk`
- PBX MCP server: `https://hutch.cybergate.lk:9443/ucp/v2/mcp` (`is_office_open`, `transfer_call`). Today `is_office_open` says the office is closed (no hours configured), so the agent creates callback requests instead of transferring until office hours are set on the PBX
- WebxPay Platform API: `https://platform-webxpay.cyber.lk` (agent service account)
- Langfuse: `http://dialog-ai-connect-cluster.cyber.lk:3000`
- Deploy folder on the host: `/opt/voice-ai-agents/hutch_webxpay_english_ai_agent`

| Agent name (dispatch rule) | Transfer extension |
| --- | --- |
| `hutch-webxpay-english-ai-agent` | `TRANSFER_EXTENSION` (default `923`) |

The `logs/` folder on the host receives fallback writes when the API is down.
The container runs as UID 10001, so that folder must be writable by it.
