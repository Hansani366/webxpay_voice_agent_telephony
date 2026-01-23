########################################
# AI AGENT NAME
########################################
ai_agent_name = "hutch-mpbx-cybergate-support-agent-demo"

########################################
# AI Agent Imports
########################################
import os

# Third-party library imports
from dotenv import load_dotenv

load_dotenv(".env")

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

# Import RAG tool
from retrieval_tool_deploy import RetrievalTool, RAGConfig

# Imports for the Cal Transfer feature
import json

# Import System Prompt
from cybergate_support_system_prompt_with_rag import (
    persona,
    pinecone_namespace_mapping,
    conversational_rules_with_tool_calls,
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
        conversational_rules_with_tool_calls,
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
    Retrive relevant information from knowledge base for a given query.
    
    Args:
        query: The search query or question (be specific)
        namespace: The namespace of the knowledge base to search in (select from given options)
        max_results: Maximum number of documents to retrieve (default: 4)
    """,
)
async def search_knowledge_base(
    query: str, namespace: str, max_results: int = 4
) -> str:
    logger.info(f"Searching documents for: {query}")

    try:
        result = _retrieval_tool.retrieve_documents(
            query,
            namespace,
            top_k=max_results,
        )

        if not result:
            return "No relevant documents found."

        response = "Search Results:\n"

        if result["context"]:
            response += f"[context]: {result['context']}\n\n"

        print("=*60")
        print(response)
        print("=*60")

        return response

    except Exception as e:
        logger.error(f"Error in document search: {str(e)}")
        return f"I encountered an error while searching for documents: {str(e)}"


########################################
# AI AGENT CONFIGURATION VARIABLES
########################################
initial_greeting_prompt = "introduce yourself"

llm_model = "gemini-live-2.5-flash-preview-native-audio-09-2025"
llm_voice = "Kore"
llm_temperature = 0.8
llm_modalities = ["AUDIO"]

vad_model = silero.VAD.load()
livekit_noise_cancellation = noise_cancellation.BVC()


########################################
# DEFINE AI AGENT
########################################
# class Assistant(Agent):
#     def __init__(self) -> None:
#         super().__init__(
#             instructions=agent_system_prompt,
#             tools=[search_knowledge_base],
#         )


########################################
# MAIN ENTRYPOINT
########################################
async def entrypoint(ctx: JobContext):

    # Connect to the Job Context
    logging.info("Starting agent session")
    await ctx.connect()

    # TODO: Uncomment the following if you need to use the JobContexnt metadata
    # raw_metadata = ctx.job.metadata
    # if raw_metadata:
    #     try:
    #         metadata = json.loads(raw_metadata)
    #     except json.JSONDecodeError:
    #         logging.warning(f"Invalid job metadata (not JSON): {raw_metadata}")
    #         metadata = {}
    # else:
    #     metadata = {}

    # logging.info(f"Job Metadata: {metadata}")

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
        headers={"call_id": call_id_full, "X-API-Key": os.getenv("MCP_API_KEY")},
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
        llm=google.beta.realtime.RealtimeModel(
            model=llm_model,
            voice=llm_voice,
            temperature=llm_temperature,
            instructions=agent_system_prompt,
            api_version="v1",
            vertexai=True,
            project="pbx-cg",
            location="us-central1",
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
