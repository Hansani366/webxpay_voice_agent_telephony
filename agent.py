########################################
# AI Agent Imports
########################################
import asyncio
import os
from typing import Literal

# Third-party library imports
from dotenv import load_dotenv

load_dotenv(".env")

########################################
# AI AGENT CONFIGURATION (from .env, see sample.env)
########################################
# Must match the agent name in the LiveKit SIP dispatch rule
ai_agent_name = os.getenv("AI_AGENT_NAME", "hutch-mpbx-cybergate-support-agent-demo")

llm_model = os.getenv("GEMINI_MODEL", "gemini-3.8-live")
llm_voice = os.getenv("GEMINI_VOICE", "Kore")
llm_temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.8"))
# Leave unset to use the plugin's default Live API version
llm_api_version = os.getenv("GEMINI_API_VERSION") or None

gcp_project = os.getenv("GOOGLE_CLOUD_PROJECT", "pbx-cg")
gcp_location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

# LiveKit core agent imports
from livekit import agents
from livekit.agents import (
    Agent,
    AgentSession,
    RoomInputOptions,
    function_tool,
    mcp,
    JobContext,
)

# LiveKit plugin imports
from livekit.plugins import google
from livekit.plugins import noise_cancellation
from livekit.plugins import silero

from livekit.plugins.turn_detector.multilingual import MultilingualModel

# Logging configuration
import logging

logger = logging.getLogger(ai_agent_name)
logging.basicConfig(level=logging.WARNING)

# Silence websocket debug spam
logging.getLogger("websockets").setLevel(logging.WARNING)
logging.getLogger("websockets.client").setLevel(logging.WARNING)
logging.getLogger("websockets.server").setLevel(logging.WARNING)

# Import RAG tool
from retrieval_tool_deploy import RetrievalTool, RAGConfig

# Import System Prompt
from cybergate_support_system_prompt_with_rag import (
    persona,
    pinecone_namespace_mapping,
    office_hours,
    conversational_rules_with_tool_calls,
    available_tools,
    general_guidelines,
    guardrails,
    language_usage_policy,
)

########################################
# COMBINED SYSTEM PROMPT
########################################
agent_system_prompt = "\n\n".join(
    [
        persona,
        pinecone_namespace_mapping,
        office_hours,
        conversational_rules_with_tool_calls,
        available_tools,
        general_guidelines,
        guardrails,
        language_usage_policy,
    ]
)

########################################
# INITIALIZE RAG CONFIGURATION
########################################
_rag_config = RAGConfig.from_env()
_retrieval_tool = RetrievalTool(_rag_config)


########################################
# DEFINE FUNCTION TOOLS
########################################
@function_tool(
    name="search_knowledge_base",
    description="""
    Retrieve relevant information from the knowledge base for a given query.

    Args:
        query: The search query in English (be specific)
        namespace: "cybergate" for Cybergate Services questions, "cyber_academy" for Cyber Academy questions
        max_results: Maximum number of documents to retrieve (default: 4)
    """,
)
async def search_knowledge_base(
    query: str,
    namespace: Literal["cybergate", "cyber_academy"],
    max_results: int = 4,
) -> str:
    logger.info(f"Searching knowledge base [{namespace}] for: {query}")

    # Pinecone/embedding calls are blocking; keep them off the audio event loop
    result = await asyncio.to_thread(
        _retrieval_tool.retrieve_documents,
        query,
        namespace,
        top_k=max_results,
    )

    if result.get("error"):
        logger.error(f"Knowledge base search failed: {result['error']}")
        return "The knowledge base is unavailable right now."

    if not result["context"]:
        return "No relevant information found in the knowledge base."

    return "Search Results:\n\n" + "\n\n---\n\n".join(result["context"])


########################################
# AI AGENT RUNTIME OBJECTS
########################################
initial_greeting_prompt = "introduce yourself"

vad_model = silero.VAD.load()
livekit_noise_cancellation = noise_cancellation.BVC()


########################################
# MAIN ENTRYPOINT
########################################
async def entrypoint(ctx: JobContext):

    # Connect to the Job Context
    logging.info("Starting agent session")
    await ctx.connect()

    # Get the call id
    call_id = ""
    call_id_full = ""
    p_cid = ""

    for participant in ctx.room.remote_participants.values():
        logging.info(f"Call Transfer | Participant: {participant}")
        if participant.attributes:
            logging.info(
                f"Call Transfer | Participant attributes: {participant.attributes}"
            )

            call_id = participant.attributes["sip.callID"]
            call_id_full = participant.attributes["sip.callIDFull"]
            p_cid = participant.attributes["sip.p_cid"]
            logging.info(f"Call Transfer | Call ID: {call_id}")
            logging.info(f"Call Transfer | Call ID Full: {call_id_full}")
            logging.info(f"Call Transfer | P-CID: {p_cid}")

            if call_id and call_id_full and p_cid:
                logging.info(f"Call Transfer | Found call_id: {call_id}")
                logging.info(f"Call Transfer | Found call_id_full: {call_id_full}")
                logging.info(f"Call Transfer | Found p_cid: {p_cid}")
                break

    # Create MCP Server instance
    mcp_server = mcp.MCPServerHTTP(
        url=os.getenv("MCP_SERVER_URL"),
        headers={"call_id": p_cid, "X-API-Key": os.getenv("MCP_API_KEY")},
    )

    # Initialize the MCP Server
    await mcp_server.initialize()

    # List all the tools from MCP server
    tools = await mcp_server.list_tools()
    logging.info("=" * 50)
    logging.info(f"Call Transfer | Tools: {tools}")
    logging.info("=" * 50)
    for tool in tools:
        logging.info(f"Call Transfer | Tool: {tool.__livekit_raw_tool_info}")
        print(tool.__livekit_raw_tool_info)
    logging.info("=" * 50)

    session = AgentSession(
        llm=google.realtime.RealtimeModel(
            model=llm_model,
            voice=llm_voice,
            temperature=llm_temperature,
            instructions=agent_system_prompt,
            vertexai=True,
            project=gcp_project,
            location=gcp_location,
            **({"api_version": llm_api_version} if llm_api_version else {}),
        ),
        vad=vad_model,
        turn_detection=MultilingualModel(),
    )

    await session.start(
        room=ctx.room,
        # Initialize the AI Agent with MCP
        agent=Agent(
            instructions=agent_system_prompt,
            mcp_servers=[mcp_server],
            tools=[search_knowledge_base],
        ),
        room_input_options=RoomInputOptions(
            noise_cancellation=livekit_noise_cancellation,
        ),
    )

    await session.generate_reply(instructions=initial_greeting_prompt)

    logger.info("Audio input enabled: %s", session.input.audio_enabled)
    logger.info("Video input enabled: %s", session.input.video_enabled)


########################################
# SAMPLE MAIN FOR STANDALONE EXECUTION
########################################
if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name=ai_agent_name,
            port=os.getenv("PORT"),
        )
    )
