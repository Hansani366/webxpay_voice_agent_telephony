########################################
# AI AGENT NAME
########################################
ai_agent_name = "hutch-mpbx-cybergate-support-agent-demo"

########################################
# AI Agent Imports
########################################
import os
import logging
import json
import asyncio

# Third-party library imports
from dotenv import load_dotenv

# LiveKit core agent imports
from livekit import agents, api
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

# Import RAG tool
from retrieval_tool_deploy import RetrievalTool, RAGConfig

# Import System Prompt
from cybergate_support_system_prompt_with_rag import (
    persona,
    pinecone_namespace_mapping,
    conversational_rules_with_tool_calls,
    general_guidelines,
    guardrails,
    language_usage_policy,
)

load_dotenv(".env")

# Logging configuration
logger = logging.getLogger(ai_agent_name)
logging.basicConfig(level=logging.WARNING)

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
# GLOBAL VARIABLES (Lightweight only)
########################################
# We use a global variable for the RAG tool but initialize it to None
# so it doesn't block the startup process.
_retrieval_tool = None

def get_retrieval_tool():
    """Lazy loader for the RAG tool"""
    global _retrieval_tool
    if _retrieval_tool is None:
        logger.info("Initializing RAG Tool connection...")
        try:
            cfg = RAGConfig.from_env()
            _retrieval_tool = RetrievalTool(cfg)
            logger.info("RAG Tool initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize RAG tool: {e}")
            raise e
    return _retrieval_tool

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
        # Lazy load the tool here instead of at top-level
        tool = get_retrieval_tool()
        
        result = tool.retrieve_documents(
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


########################################
# MAIN ENTRYPOINT
########################################
async def entrypoint(ctx: JobContext):

    # Connect to the Job Context
    logging.info("Starting agent session")
    await ctx.connect()

    # --- METADATA EXTRACTION ---
    raw_metadata = ctx.job.metadata
    metadata = {}
    
    if raw_metadata:
        try:
            metadata = json.loads(raw_metadata)
        except json.JSONDecodeError:
            logging.warning(f"Invalid job metadata (not JSON): {raw_metadata}")
            metadata = {}
    
    logging.info(f"Job Metadata: {metadata}")

    # Extract call_id safely
    call_id = metadata.get("call_id", "")
    
    if not call_id:
        logging.warning("No call_id found in dispatch metadata!")
    # ---------------------------

    # Create MCP Server instance
    mcp_server = mcp.MCPServerHTTP(
        url=os.getenv("MCP_SERVER_URL"),
        headers={"call_id": call_id, "X-API-Key": os.getenv("MCP_API_KEY")},
    )

    # Initialize the MCP Server
    await mcp_server.initialize()

    # List all the tools from MCP server
    tools = await mcp_server.list_tools()
    for tool in tools:
        print(tool.__livekit_raw_tool_info)

    # --- MOVED HEAVY INITIALIZATIONS HERE ---
    # Load VAD model here so it doesn't block worker startup
    logger.info("Loading VAD model...")
    vad_model = silero.VAD.load()
    
    # Initialize Noise Cancellation
    livekit_noise_cancellation = noise_cancellation.BVC()
    # ----------------------------------------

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
# DISPATCH FUNCTION (Callable externally)
########################################
async def create_explicit_dispatch(room_name: str, call_id: str):
    """
    Function to dispatch the agent to a room with a specific call_id.
    """
    lkapi = api.LiveKitAPI(
        os.getenv("LIVEKIT_URL"),
        os.getenv("LIVEKIT_API_KEY"),
        os.getenv("LIVEKIT_API_SECRET"),
    )

    # Must match the 'ai_agent_name' in your worker script
    target_agent_name = ai_agent_name

    # Pack the call_id into a JSON dictionary
    metadata_payload = {
        "call_id": call_id
    }

    print(f"Dispatching to room '{room_name}' with Call ID: {call_id}")

    try:
        # --- FIXED: Use CreateAgentDispatchRequest Object ---
        dispatch_request = api.CreateAgentDispatchRequest(
            room=room_name,
            agent_name=target_agent_name,
            metadata=json.dumps(metadata_payload)
        )
        
        dispatch = await lkapi.agent_dispatch.create_dispatch(dispatch_request)
        # --------------------------------------------------

        print(f"✅ Success! Dispatch ID: {dispatch.id}")
        return dispatch

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await lkapi.aclose()


########################################
# WORKER EXECUTION
########################################
if __name__ == "__main__":
    # This block only runs when you execute 'python agent.py' directly.
    # It starts the worker listener.
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name=ai_agent_name,
            port=int(os.getenv("PORT", 8081)), 
        )
    )