# Telegram Userbot with Memory & File Query

This project transforms a simple console chatbot into a Telegram Userbot using `Telethon`, `LangChain`, and `Groq LLM`.
It acts as a personal assistant that responds to messages from allowed users (including yourself) in private chats.

## Features
- **Telegram Userbot:** Runs on your Telegram account and responds to private messages.
- **Persistent Memory:** Conversations are saved to `chat_history.json` and persist across restarts.
- **File Query:** Can read local `.md` files and answer questions based on their content.
- **Privacy:** Only responds to users specified in `ALLOWED_USER_ID`.
- **Smart Responses:** Uses Groq LLM for context-aware answers.

## Setup

1. **Clone the repository**
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure Environment:**
   Create a `.env` file with the following:
   ```env
   GROQ_API_KEY=your_groq_api_key
   API_ID=your_telegram_api_id
   API_HASH=your_telegram_api_hash
   ALLOWED_USER_ID=12345678,87654321  # Comma-separated user IDs
   SESSION_NAME=memory_bot_session
   ```
   *   Get `API_ID` and `API_HASH` from [https://my.telegram.org](https://my.telegram.org).
   *   Get `GROQ_API_KEY` from Groq Cloud.
   *   `ALLOWED_USER_ID`: Your Telegram User ID (and any others you want the bot to reply to).

4. **Run the Userbot:**
   ```bash
   python Memory_bot.py
   ```
   *   On the first run, it will ask for your phone number and login code to create the session file.

## Usage

*   **Chat:** Send a message to the account running the bot (if you are an allowed user) or have an allowed user message you.
    *   Example: `Hello, how are you?`
*   **File Query:**
    *   Place a markdown file (e.g., `info.md`) in the bot's directory.
    *   Send a command: `read info.md, What is this file about?`
    *   The bot will read `info.md` and answer based on its content.

## Notes
*   The bot only responds in **private chats**.
*   It ignores messages from users not in `ALLOWED_USER_ID`.
