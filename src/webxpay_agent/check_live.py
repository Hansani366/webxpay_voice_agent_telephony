"""Check which Gemini Live options the configured model accepts.

Run where the Vertex service account key is (the server):
    docker exec hutch-webxpay-final-english-ai-agent uv run python -m webxpay_agent.check_live

It opens one short text-only session per option (a few tokens each) and prints
OK or FAILED. Turn on GEMINI_PROACTIVE_AUDIO / GEMINI_AFFECTIVE_DIALOG only for
options that print OK: an unsupported option makes every call fail at connect.
"""

import asyncio

from google import genai
from google.genai import types

from . import config


async def _check(label: str, **options) -> bool:
    client = genai.Client(vertexai=True, project=config.GCP_PROJECT, location=config.GCP_LOCATION)
    live_config = types.LiveConnectConfig(response_modalities=["AUDIO"], **options)
    try:
        async with client.aio.live.connect(model=config.LLM_MODEL, config=live_config) as session:
            await session.send_client_content(
                turns=types.Content(role="user", parts=[types.Part(text="Say OK.")]),
                turn_complete=True,
            )
            async for message in session.receive():
                if message.server_content and message.server_content.turn_complete:
                    break
    except Exception as e:  # noqa: BLE001
        print(f"FAILED  {label}: {type(e).__name__}: {str(e)[:300]}")
        return False
    print(f"OK      {label}")
    return True


async def _main() -> None:
    print(f"Model {config.LLM_MODEL} on Vertex ({config.GCP_PROJECT}, {config.GCP_LOCATION})")
    if not await _check("baseline (current settings)"):
        print("The baseline failed, so the results below mean nothing. Fix the credentials first.")
        return
    await _check("GEMINI_PROACTIVE_AUDIO",
                 proactivity=types.ProactivityConfig(proactive_audio=True))
    await _check("GEMINI_AFFECTIVE_DIALOG", enable_affective_dialog=True)


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(_main(), timeout=120))
