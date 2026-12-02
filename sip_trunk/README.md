# SIP trunk: WebxPay Final English AI Agent

This folder sets up the inbound SIP trunk and dispatch rule on the self-hosted
LiveKit server for the `final_webxpay_voice_ai_agent` voice agent.

| Item | Value |
| --- | --- |
| LiveKit project | `aikit-uc2-hutch-cybergate` |
| LiveKit URL | `wss://aikit.hutch.cybergate.lk` |
| Agent name (`AI_AGENT_NAME`) | `hutch-webxpay-final-english-ai-agent` |
| Trunk number (SIP user part) | `hutch-webxpay-final-english-ai-agent` |
| Room prefix | `call-` |

## Files

| File | Purpose |
| --- | --- |
| `inbound-trunk.json` | Inbound trunk: number, allowed Hutch PBX IPs, and the `P-CID` header mapped to `sip.p_cid` (the agent needs it for call transfers) |
| `dispatch-rule.json` | Dispatch rule: sends each call to its own `call-` room and dispatches the agent by `agentName` |
| `ids.md` | The trunk and dispatch rule IDs after they are created |

## Create the trunk and dispatch rule

### 1. Select the LiveKit project

Check whether the project is already configured and is the default (marked `*`):

```bash
lk project list
```

If it is not listed, add it (the key and secret are `LIVEKIT_API_KEY` and
`LIVEKIT_API_SECRET` in the agent's `.env`):

```bash
lk project add aikit-uc2-hutch-cybergate --url wss://aikit.hutch.cybergate.lk --api-key <LIVEKIT_API_KEY> --api-secret <LIVEKIT_API_SECRET> --default
```

If it is listed but not the default:

```bash
lk project set-default aikit-uc2-hutch-cybergate
```

### 2. Check what already exists

```bash
lk sip inbound list
lk sip dispatch list
```

Do not create a second trunk with the number `hutch-webxpay-final-english-ai-agent`.
If one is already there, update it instead (see `6. updating-the-any-trunk/` in the self_hosted_lk_cloud_sip_trunking_latest repo).

### 3. Create the inbound trunk

Run this from this folder:

```bash
cd sip_trunk   # from the agent repo root
lk sip inbound create inbound-trunk.json
```

The output gives the trunk ID:

```
Using default project [aikit-uc2-hutch-cybergate]
SIPTrunkID: ST_xxxxxxxxxxxx
```

### 4. Put the trunk ID in the dispatch rule

In `dispatch-rule.json`, replace `ST_REPLACE_WITH_NEW_TRUNK_ID` with the new
`ST_...` ID. Or, on macOS:

```bash
sed -i '' 's/ST_REPLACE_WITH_NEW_TRUNK_ID/ST_xxxxxxxxxxxx/' dispatch-rule.json
```

### 5. Create the dispatch rule

```bash
lk sip dispatch create dispatch-rule.json
```

The output gives the dispatch rule ID:

```
Using default project [aikit-uc2-hutch-cybergate]
SIPDispatchRuleID: SDR_xxxxxxxxxxxx
```

### 6. Check and record the IDs

```bash
lk sip inbound list
lk sip dispatch list
```

Write both IDs in `ids.md`.

## Agent side

Calls reach the agent only when the dispatch rule's `agentName` equals the
agent's `AI_AGENT_NAME`. In the agent's deploy folder on the server:

- `.env`: `AI_AGENT_NAME=hutch-webxpay-final-english-ai-agent`
- `.env`: a `PORT` no other agent on the host uses (not 7880, 7881 or 5060)
- `docker-compose.yml`: container name `hutch-webxpay-final-english-ai-agent`

Then deploy and check that the worker registers:

```bash
docker compose up -d --build
docker compose logs -f        # look for "registered worker"
```

## Hutch MPBX side

- Create a SIP user that sends calls to
  `hutch-webxpay-final-english-ai-agent@<LiveKit SIP address>`. The calls must
  come from one of the IPs in `allowedAddresses`.
- Create a call flow that routes the WebxPay number to that SIP user.

## Test

Call the WebxPay number. If the call does not reach the agent, check in this
order (see `7. order_of_checking_logs/order.md` in the self_hosted_lk_cloud_sip_trunking_latest repo):

1. The agent registered with LiveKit (`docker compose logs`).
2. The SIP call reached LiveKit (SIP service logs).
3. A SIP trace, if the call is rejected.
4. The agent container logs.

## Remove the trunk and dispatch rule

```bash
lk sip dispatch delete SDR_xxxxxxxxxxxx
lk sip inbound delete ST_xxxxxxxxxxxx
```
