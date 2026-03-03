# Local Testing
- uv venv --python 3.11
- source .venv/bin/activate
- uv sync
- uv run agent.py start

# Live Testing
- Call These Numbers to Test the Voice AI Agents
    - `072 753 2695` (Direct Call or Dialog UCP)
    - `075 338 2100` (Whatsapp Call)

# Platform Details
- Hutch uc2
    - Platform URL: `https://uc2.hutch.cybergate.lk/portal/reports/users-activity`
    - Account: `Cybergate Demo (child of Admin)`
    - Callflow: `Main_Menu`
    - SIP users:
        - 1st user: `SLT Support`
            - `Chanka AI_Agent_SLT_Support`
                - Name: `AI_Agent_SLT_Support - LVKit Cloud - Inbound`
                - SIP URI: `sip:slt-support-ai-agent@dialog-ai-connect-cluster.cyber.lk`

        - 2nd user: `SLT Enterprise`
            - `Chanka AI_Agent_SLT_Enterprise`
                - Name: `AI_Agent_SLT_Enterprise - LVKit Cloud - Inbound`
                - SIP URI: `sip:slt-enterprise-ai-agent@dialog-ai-connect-cluster.cyber.lk`

        - 4th user: `Fintech`
            - `Chanka AI_Agent_FinTech`
                - Name: `AI_Agent_FinTech - LVKit Cloud - Inbound`
                - SIP URI: `sip:fintech-support-ai-agent@dialog-ai-connect-cluster.cyber.lk`
            
        <!-- - 5th user: `Cybergate`
            - `Chanka AI_Agent_Cybergate`
                - Name: `AI_Agent_Cybergate - LVKit Cloud - Inbound`
                - SIP URI: `sip:hutch-oc-ai-agent@aikit.hutch.cybergate.lk` -->

        - 5th user: `CFC Pharmacy > Livekit Cloud AI Agent`
            - `Chanka AI_Agent_CFC_Managed_Cloud`
                - Name: `AI_Agent_CFC_Managed_Cloud_Dialog LVKit - Inbound`
                - SIP URI: `sip:+94765662455@sip:3pac6kyvtzh.sip.livekit.cloud` 
            
        - 6th user: `CFC Pharmacy`
            - `Chanka AI_Agent_CFC_Diaog_OC`
                - Name: `AI_Agent_CFG_Dialog LVKit - Inbound`
                - SIP URI: `sip:dialog-oc-ai-agent@uc13.hutch.cybergate.lk:5062`

        - 9th user: `Hutch Enterprise`
            - `Chanka AI_Agent_CG_Hutch_OC`
                - Name: `AI_Agent_CG_Hutch LVKit - Inbound`
                - SIP URI: `sip:hutch-oc-ai-agent@uc13.hutch.cybergate.lk:5062`
            
        - 3rd user: xxxxx
        - 7th user: xxxxx
        - 8th user: xxxxx
        - 10th user: xxxxx
        - 11th user: xxxxx

- Dialog
    - Platform URL: `https://dialog.cybergate.lk/portal/reports/users-activity`
    - Account: not configured yet
    - Callflow: not configured yet
    - SIP users: not configured yet

# Configuration Details
- Dialog AI Agents
    - Livekit Details
        - LIVEKIT_URL: `wss://dialog-ai-connect-cluster.cyber.lk`
        - LIVEKIT_API_KEY: hidden for security purposes
        - LIVEKIT_API_SECRET: hidden for security purposes

    - MCP Details
        - MCP_SERVER_URL: not enabled yet
        - MCP_API_KEY: not enabled yet

- Hutch AI Agents
    - Livekit Details
        - LIVEKIT_URL: `wss://aikit.hutch.cybergate.lk`
        - LIVEKIT_API_KEY: hidden for security purposes
        - LIVEKIT_API_SECRET: hidden for security purposes

    - MCP Details
        - MCP_SERVER_URL: `https://uc2.hutch.cybergate.lk:9443/ucp/v2/mcp`
        - MCP_API_KEY: hidden for security purposes

- SIP Trunk Details
    - Refer to the SIP trunk configuration repo

| Agent Name (from Dispatch Rule) | Number (from Inbound Rule) | SIP URI | Extension |
| --- | --- | --- | --- |
| hutch-mpbx-cybergate-support-agent-demo | hutch-oc-ai-agent | `sip:hutch-oc-ai-agent@uc13.hutch.cybergate.lk:5062` | 9 |
| dialog-mpbx-cfc-pharmacy-agent-demo | dialog-oc-ai-agent | `sip:dialog-oc-ai-agent@uc13.hutch.cybergate.lk:5062` | 6 |

# Important Details
- Dialog AI Agents
    - `SLT Support`
    - `SLT Enterprise`
    - `Fintech`

- Hutch AI Agents
    - `Cybergate`
    - `CFC Pharmacy`
    - `Hutch Enterprise`
