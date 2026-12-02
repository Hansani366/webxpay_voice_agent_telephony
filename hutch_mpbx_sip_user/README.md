# SIP user in Hutch MPBX: WebxPay Final English AI Agent

The Hutch MPBX sends WebxPay calls to LiveKit through a **SIP URI** entry.
This entry points at the LiveKit inbound trunk in [`../sip_trunk/`](../sip_trunk/).
Create the trunk and dispatch rule first.

| Item | Value |
| --- | --- |
| LiveKit inbound trunk | `ST_MUUhpxyCsKxw` (see [`../sip_trunk/ids.md`](../sip_trunk/ids.md)) |
| Trunk number (SIP user part) | `hutch-webxpay-final-english-ai-agent` |
| LiveKit SIP host | `aikit.hutch.cybergate.lk` (same host as `uc13.hutch.cybergate.lk`) |
| SIP URI | `sip:hutch-webxpay-final-english-ai-agent@aikit.hutch.cybergate.lk` |

The format is `sip:<inbound_trunk_number>@<self_hosted_livekit_sip_host>`. The
other agents use the same format (see `4. hutch-smart-pbx-sip-users/` in the
self_hosted_lk_cloud_sip_trunking_latest repo).

## Steps

1. In Hutch MPBX, open the SIP URI section, where the existing
   "AI_Agent_… - LVKit Cloud - Inbound" entries are, and add a new SIP URI:
   - **Name:** `AI_Agent_WebxPay_Final_English - LVKit - Inbound` (only a label)
   - **SIP URI:** `sip:hutch-webxpay-final-english-ai-agent@aikit.hutch.cybergate.lk`

   The user part must match the trunk's `numbers` value in
   [`../sip_trunk/inbound-trunk.json`](../sip_trunk/inbound-trunk.json) exactly.
2. No username or password is needed. The trunk accepts calls by source IP
   (`allowedAddresses`). The PBX must send the call from one of these IPs:
   - `172.104.160.201`
   - `161.118.236.117`
   - `168.138.183.42`
   - `161.118.211.91`
   - `10.3.1.221`
   - `10.3.1.77`
   - `10.3.1.78`
3. The PBX must send the `P-CID` header on the INVITE. The trunk maps it to
   `sip.p_cid`, and the agent needs it for call transfers. The other agents on
   the same PBX already get it.
4. Create a call flow that routes the WebxPay number to this SIP URI.
5. Check that the transfer extension exists (`TRANSFER_EXTENSION`, default `923`).
6. Set the office hours. If they are not set, every transfer becomes a callback case.
7. Create an MCP API key (Settings → Account → API Keys) and put it in the
   server's `.env` as `MCP_API_KEY`.

## Test

Call the WebxPay number and listen for the greeting. If the call does not reach
the agent, check in this order:

1. The agent registered with LiveKit: `docker compose logs -f` shows "registered worker".
2. The LiveKit SIP service logs show the INVITE for `hutch-webxpay-final-english-ai-agent`.
   If it was rejected, the source IP or the number does not match the trunk.
3. A SIP trace, if the call is still rejected.
4. The agent container logs.

## Change or remove

To point the PBX at a different agent, edit the SIP URI and change only the user
part (the trunk number). To remove it, delete the SIP URI entry and the call
flow that uses it.
