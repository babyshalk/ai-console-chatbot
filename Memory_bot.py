import os
import json
import re
import asyncio
from dotenv import load_dotenv
from telethon import TelegramClient, events
from langchain_groq import ChatGroq

# Load environment variables
load_dotenv()

# Configuration
# Ensure these are read correctly even if they are integers in .env
API_ID = os.getenv("API_ID")
if API_ID:
    try:
        API_ID = int(API_ID)
    except ValueError:
        pass # Let Telethon handle or error out later

API_HASH = os.getenv("API_HASH")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SESSION_NAME = os.getenv("SESSION_NAME", "memory_bot_session")
ALLOWED_USER_IDS_RAW = os.getenv("ALLOWED_USER_ID", "")

# Parse allowed user IDs
ALLOWED_USER_IDS = []
if ALLOWED_USER_IDS_RAW:
    try:
        # Split by comma and strip whitespace
        parts = [p.strip() for p in ALLOWED_USER_IDS_RAW.split(",") if p.strip()]
        ALLOWED_USER_IDS = [int(p) for p in parts]
    except ValueError:
        print("Warning: ALLOWED_USER_ID contains invalid values. Use comma-separated integers.")

class BotBrain:
    def __init__(self, history_file="chat_history.json"):
        self.history_file = history_file
        # Initialize ChatGroq
        # Note: ChatGroq expects API key via environment variable GROQ_API_KEY usually,
        # or we can pass it explicitly.
        self.llm = ChatGroq(model="openai/gpt-oss-20b", api_key=GROQ_API_KEY)
        self.history = self.load_history()

    def load_history(self):
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r") as f:
                    data = json.load(f)
                    # Convert list of lists/dicts back to tuples/objects if necessary
                    # LangChain expects (role, content) tuples or BaseMessage objects
                    # If we saved as [["user", "msg"], ["ai", "msg"]], that works for some invoke methods
                    # but let's ensure consistency.
                    return [tuple(x) for x in data]
            except json.JSONDecodeError:
                return []
        return []

    def save_history(self):
        with open(self.history_file, "w") as f:
            json.dump(self.history, f, indent=2)

    def process_file_query(self, filename, question):
        if not os.path.exists(filename):
            return f"Error: File '{filename}' not found."

        try:
            with open(filename, "r") as f:
                content = f.read()

            # Create a prompt with the file context
            # We don't append this to persistent history usually, as it's a specific query?
            # Or do we? The user didn't specify.
            # I will treat it as a one-off query to avoid polluting main chat history with large file dumps.
            messages = [
                ("system", f"You are a helpful assistant. Answer the user's question based on the following content:\n\n{content}"),
                ("user", question)
            ]
            response = self.llm.invoke(messages)
            return response.content
        except Exception as e:
            return f"Error reading file or processing query: {str(e)}"

    def process_chat(self, user_message):
        # Append user message to history
        self.history.append(("user", user_message))

        try:
            # Get response from LLM
            response = self.llm.invoke(self.history)
            content = response.content

            # Append AI response to history
            self.history.append(("ai", content))

            # Save history
            self.save_history()

            return content
        except Exception as e:
            # In case of error, remove the user message so we don't get stuck?
            # Or keep it? keeping it might cause repeated errors.
            # Let's remove the last user message if LLM fails.
            if self.history and self.history[-1][0] == "user":
                self.history.pop()
            return f"Error processing chat: {str(e)}"

# Global instance for use in event handler
brain = BotBrain()

# Initialize Telegram Client
# We wrap this in a check to allow importing this file without running the client immediately (for testing)
client = None
if __name__ == "__main__":
    if API_ID and API_HASH:
        client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

        @client.on(events.NewMessage(incoming=True))
        async def handle_message(event):
            # Filter 1: Only Private Chats
            if not event.is_private:
                return

            # Filter 2: Only Allowed Users
            sender_id = event.sender_id
            if sender_id not in ALLOWED_USER_IDS:
                return

            message_text = event.message.text
            if not message_text:
                return

            # Check for "read file" command
            # Regex: start with "read", whitespace, capture filename, separator (comma or space), capture question
            match = re.match(r"^read\s+([\w\.-]+)[,\s]\s*(.+)", message_text, re.IGNORECASE | re.DOTALL)

            response_text = ""
            if match:
                filename = match.group(1)
                question = match.group(2)
                print(f"File Query detected: File={filename}, Question={question}")
                # Use run_in_executor to avoid blocking the asyncio loop with synchronous file I/O or LLM calls
                loop = asyncio.get_event_loop()
                response_text = await loop.run_in_executor(None, brain.process_file_query, filename, question)
            else:
                print(f"Normal Chat detected: {message_text}")
                loop = asyncio.get_event_loop()
                response_text = await loop.run_in_executor(None, brain.process_chat, message_text)

            if response_text:
                await event.reply(response_text)

        print("Starting Memory Bot Userbot...")
        print(f"Allowed User IDs: {ALLOWED_USER_IDS}")
        client.start()
        client.run_until_disconnected()
    else:
        print("Error: API_ID and API_HASH must be set in .env")
