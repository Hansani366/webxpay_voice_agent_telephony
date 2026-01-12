instead of passing the call_id to through manual python code dispatch,
seba asked to get it as followed

```python
    # Get the call id
    call_id = ""

    for participant in ctx.room.remote_participants.values():
        logging.info(f"Call Transfer | Participant: {participant}")
        if participant.attributes:
            logging.info(
                f"Call Transfer | Participant attributes: {participant.attributes}"
            )
            call_id = participant.attributes.get("sip.callId", "")
            logging.info(f"Call Transfer | Call ID: {call_id}")
            if call_id:
                break
```