# Deployment Guide

How to make the WebxPay voice agent answer calls, from code to a test call.

## 1. Code

- Push the code to the `main` branch.

## 2. Deploy the agent on the LiveKit server

1. Log in to the server:
   ```bash
   ssh <user>@<livekit-server>
   ```
2. Check Docker:
   ```bash
   docker --version && docker compose version
   ```
3. Check that the agent's port is free. No output means it is free:
   ```bash
   sudo ss -ltnp | grep 8021
   ```
   The agent uses host networking, so its port must not clash with LiveKit (7880, 7881), SIP (5060) or another agent.
4. Get the code:
   ```bash
   sudo mkdir -p /opt/voice-ai-agents && cd /opt/voice-ai-agents
   sudo git clone <repo-url> hutch_webxpay_final_english_ai_agent
   sudo chown -R $USER: hutch_webxpay_final_english_ai_agent && cd hutch_webxpay_final_english_ai_agent
   ```
5. Add the secret files:
   - Run `cp sample.env .env` and fill in the real values. Set `PORT` to the free port.
   - Copy the Vertex AI service account key here as `vertex_ai_service_account_key.json`.
6. Set permissions. The container runs as user 10001:
   ```bash
   mkdir -p logs && sudo chown 10001 logs vertex_ai_service_account_key.json
   ```
7. Build and start:
   ```bash
   docker compose up -d --build
   ```
8. Check the logs. Look for "registered worker" and no errors:
   ```bash
   docker compose logs -f
   ```

## 3. LiveKit SIP service

- Run the LiveKit SIP service next to the LiveKit server.
- Open the SIP port (5060) and the RTP media ports to the Hutch PBX.

## 4. SIP inbound trunk and dispatch rule in LiveKit

- Create an inbound trunk with the WebxPay number. Allow the Hutch PBX by IP address or by username and password.
- Create a dispatch rule with `agentName` set to `hutch-webxpay-final-english-ai-agent`. It must match `AI_AGENT_NAME` in `.env`.

## 5. SIP user in Hutch MPBX

- Create a SIP user that sends calls to LiveKit's SIP address. Use the same IP address or login as the inbound trunk.
- Step by step: [`hutch_mpbx_sip_user/README.md`](../hutch_mpbx_sip_user/README.md).

## 6. Call flow and number in Hutch MPBX

- Create a call flow that routes the WebxPay number to the SIP user.
- Make sure the transfer extension exists (`TRANSFER_EXTENSION`, default 923).
- Set the office hours. If they are not set, every transfer becomes a callback case.
- Create an MCP API key (Settings → Account → API Keys) and put it in `.env` as `MCP_API_KEY`.

## 7. Test

- Call the number and listen for the greeting.
- Look up merchant `WX10231` and transaction `TXN78241`.
- Stay silent for 8 seconds. The agent should repeat its question.
- Ask for a human. The call should transfer, or create a callback case if the office is closed.

## Update

```bash
cd /opt/voice-ai-agents/hutch_webxpay_final_english_ai_agent
git pull && docker compose up -d --build
```

## Notes

- The agent needs about 2 GB of free RAM for its models.
- If the GitHub repo is private, `git clone` on the server needs a GitHub token or a deploy key.
- To turn on `GEMINI_PROACTIVE_AUDIO` or `GEMINI_AFFECTIVE_DIALOG`, first check that the model accepts them:
  ```bash
  docker exec hutch-webxpay-final-english-ai-agent uv run python -m webxpay_agent.check_live
  ```
  Set an option to `true` only if it prints OK.
