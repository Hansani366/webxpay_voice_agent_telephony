Changes:
    - Code is same as the previous round
    - But I deleted the Dispatch rule from SIP trunking and used the manual trigger

Result:
    - Call didnt routed correctly
    - Agent didnt answer
    - But I got the call_id somehow

Next steps:
    - Find out a sample code to dispatch ai agents manually may be from seba or ned
    - and also check for examples provided by livekit also
    - and also check for github examples written by other developers also

Reference:
    - Dispatch via API 
        - You can explicitly dispatch an agent to a room using the `AgentDispatchService` API
    - https://docs.livekit.io/agents/server/agent-dispatch/#via-api > PYTHON
