"""Worker entrypoint: one job per inbound SIP call.

Run with `uv run python -m webxpay_agent <start|dev|download-files>`.
"""

import asyncio
import logging

from livekit import agents
from livekit.agents import AgentSession, JobContext, room_io
from livekit.agents.voice.events import UserStateChangedEvent
from livekit.plugins import google, noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from . import config
from .agent import CallState, WebxPayAgent, hang_up
from .client import WebxPayClient
from .pbx import connect_pbx
from .prompts import initial_greeting_prompt, silence_goodbye, silence_reprompt
from .tracing import setup_langfuse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(config.AI_AGENT_NAME)
for noisy in ("websockets", "websockets.client", "websockets.server", "httpx", "httpcore"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

# Fail at worker start (not mid-call) if the WebxPay API settings are missing
WebxPayClient()

vad_model = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    logger.info("Starting agent session in room %s", ctx.room.name)
    await ctx.connect()

    participant = await ctx.wait_for_participant()
    attrs = participant.attributes or {}
    p_cid = attrs.get("sip.p_cid", "")
    state = CallState(
        call_id=attrs.get("sip.callID") or ctx.room.name,
        caller=attrs.get("sip.phoneNumber", ""),
    )
    logger.info("Call %s from %s (p_cid=%s)", state.call_id, state.caller or "unknown", p_cid)

    tracer_provider = setup_langfuse(session_id=state.call_id)

    client = WebxPayClient()
    await client.start()

    # The PBX MCP server serves is_office_open and transfer_call
    pbx = connect_pbx(p_cid)

    async def on_shutdown(reason: str = "") -> None:
        try:
            await client.record_call(
                call_id=state.call_id, caller=state.caller,
                verified_merchant_id=state.verified_merchant_id,
                cases=state.cases, ending=state.ending,
            )
        finally:
            await client.aclose()
            if tracer_provider:
                tracer_provider.force_flush()

    ctx.add_shutdown_callback(on_shutdown)

    session = AgentSession(
        llm=google.realtime.RealtimeModel(
            model=config.LLM_MODEL,
            voice=config.LLM_VOICE,
            temperature=config.LLM_TEMPERATURE,
            vertexai=True,
            project=config.GCP_PROJECT,
            location=config.GCP_LOCATION,
            **({"api_version": config.LLM_API_VERSION} if config.LLM_API_VERSION else {}),
            # Sent only when switched on, so the default setup is unchanged
            **({"proactivity": True} if config.LLM_PROACTIVE_AUDIO else {}),
            **({"enable_affective_dialog": True} if config.LLM_AFFECTIVE_DIALOG else {}),
        ),
        vad=vad_model,
        turn_detection=MultilingualModel(),
        user_away_timeout=config.SILENCE_TIMEOUT_S,
    )

    # ---------- silence watchdog ----------
    silent_prompts = 0

    async def handle_silence() -> None:
        nonlocal silent_prompts
        if state.ending_in_progress:
            return
        silent_prompts += 1
        if silent_prompts == 1:
            # No tools: the re-prompt only brings the caller back, it never acts
            await session.generate_reply(instructions=silence_reprompt, tool_choice="none")
            # Leave "away" so a second silence fires the event again
            session.reset_away_timer()
        else:
            state.ending = "no_response"
            await session.generate_reply(instructions=silence_goodbye, tool_choice="none")
            await hang_up(ctx, state)

    @session.on("user_state_changed")
    def _on_user_state(ev: UserStateChangedEvent) -> None:
        nonlocal silent_prompts
        if ev.new_state == "speaking":
            silent_prompts = 0
        elif ev.new_state == "away":
            asyncio.create_task(handle_silence())

    await session.start(
        room=ctx.room,
        agent=WebxPayAgent(client=client, state=state, job_ctx=ctx, pbx=pbx),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=noise_cancellation.BVCTelephony(),
            ),
        ),
    )

    await session.generate_reply(instructions=initial_greeting_prompt)


def run() -> None:
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name=config.AI_AGENT_NAME,
            port=config.PORT,
        )
    )
