- Ask Seba What should be the value for call_id
    - Because I didnt get it from the JonContext metadata

Seba said:
    - Hey, When you dispatch agent, You need send call id on the metadata
    - https://docs.livekit.io/agents/server/agent-dispatch/#via-api
    - We need to figure out in your case how to do it

What did I found:
    - https://docs.livekit.io/agents/server/agent-dispatch/#job-metadata
        - Explicit dispatch allows you to pass metadata to the agent, available in the JobContext. This is useful for including details such as the user's ID, name, or phone number.
        - The metadata field is a string. LiveKit recommends using JSON to pass structured data.
    
    - Example: https://docs.livekit.io/agents/server/agent-dispatch/#via-api

In my mind:
    - I think this is all about the dispatch rule we create
    - There are several ways to dispatch and we use the https://docs.livekit.io/agents/server/agent-dispatch/#via-api Via API option (other options are Dispatch from inbound SIP calls and Dispatch on participant connection)
    - So we need to find a way to pass the call_id to the dispatch rule via API

Dispatch json I have written for this Voice AI Agent:

``` json
{
    "dispatch_rule": {
        "rule": {
            "dispatchRuleIndividual": {
                "roomPrefix": "call-"
            }
        },
        "trunkIds": [
            "ST_MoDSWaaCdq6a"
        ],
        "name": "hutch-mpbx-cybergate-support-demo",
        "roomConfig": {
            "agents": [
                {
                    "agentName": "hutch-mpbx-cybergate-support-agent-demo"
                }
            ]
        }
    }
}
```

Additional reads:
    - Job metadata: https://docs.livekit.io/agents/server/job/#metadata

I think I need to update the Livekit Server code to send the job metadata like call_id during call dispatch to access the call id in voice ai agent:
    - https://docs.livekit.io/agents/server/lifecycle/#overview

Kalin mata ahu una widiyata, agent dispatch ekedi, api Explicit Agent Dispatch ekak karanawanm ehema, apita puluwan eke job metadata pass karanna. Ethakota menna me mn use karala thiyena https://docs.livekit.io/agents/server/agent-dispatch/#via-api wala Livekit CLI kiyana method ekatath ehema kara haki

Habay aula thiyenne Call Id ekak randomly generate wenne na ethendi. ekama eka hardcode karala thama denna wenne. 

E nisa https://docs.livekit.io/agents/server/agent-dispatch/#via-api wala Python kiyana option eke thiyena widiyata code ekak liyala wade goda da ganna puluwan wage mn hithanne (danata therena widiyata).
