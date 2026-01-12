import asyncio
import os
from dotenv import load_dotenv

# Import the dispatch function from your main agent file
from agent import create_explicit_dispatch

load_dotenv(".env")

if __name__ == "__main__":
    # --- CONFIGURATION ---
    TARGET_ROOM = "test-room-01"
    CALL_ID = "call_user_555123"
    # ---------------------

    print(f"--- Triggering Agent Dispatch ---")
    
    # Run the async dispatch function
    asyncio.run(create_explicit_dispatch(TARGET_ROOM, CALL_ID))