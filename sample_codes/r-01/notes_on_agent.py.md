- automatic dispatch won’t occur when you specify an agent_name

- That's why we create a Dispatch rule json and enable it via Livekit CLI in Sip trunking repo

``` python
if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name=ai_agent_name,
            port=os.getenv("PORT"),
        )
    )
```

- then we need to write the dispatch function and a function call to trigger it
    - i have written dispatch function in `agent.py`
    - i have written a function call to trigger it in `trigger_dispatch.py`