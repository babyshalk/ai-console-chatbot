import unittest
from unittest.mock import MagicMock, patch
import os
import json

# Set dummy env vars before import
os.environ["GROQ_API_KEY"] = "dummy_key"
os.environ["API_ID"] = "12345"
os.environ["API_HASH"] = "dummy_hash"

# Now import the module to test
from Memory_bot import BotBrain

class TestBotBrain(unittest.TestCase):
    def setUp(self):
        self.history_file = "test_history.json"
        # Clear history file if exists
        if os.path.exists(self.history_file):
            os.remove(self.history_file)

    def tearDown(self):
        # Clean up
        if os.path.exists(self.history_file):
            os.remove(self.history_file)

    @patch("Memory_bot.ChatGroq")
    def test_initialization(self, MockChatGroq):
        # We need to re-instantiate because the global one was created at import time
        brain = BotBrain(history_file=self.history_file)
        self.assertEqual(brain.history, [])
        MockChatGroq.assert_called()

    @patch("Memory_bot.ChatGroq")
    def test_save_and_load_history(self, MockChatGroq):
        brain = BotBrain(history_file=self.history_file)
        brain.history = [("user", "hello"), ("ai", "hi")]
        brain.save_history()

        # New instance to test loading
        brain2 = BotBrain(history_file=self.history_file)
        self.assertEqual(brain2.history, [("user", "hello"), ("ai", "hi")])

    @patch("Memory_bot.ChatGroq")
    def test_process_chat(self, MockChatGroq):
        # Mock the LLM response
        mock_llm_instance = MockChatGroq.return_value
        mock_response = MagicMock()
        mock_response.content = "I am a bot"
        mock_llm_instance.invoke.return_value = mock_response

        brain = BotBrain(history_file=self.history_file)
        response = brain.process_chat("Who are you?")

        self.assertEqual(response, "I am a bot")
        self.assertEqual(len(brain.history), 2)
        self.assertEqual(brain.history[0], ("user", "Who are you?"))
        self.assertEqual(brain.history[1], ("ai", "I am a bot"))

    @patch("Memory_bot.ChatGroq")
    def test_process_file_query(self, MockChatGroq):
        # Create a dummy file
        with open("dummy.md", "w") as f:
            f.write("This is a dummy file content.")

        try:
            mock_llm_instance = MockChatGroq.return_value
            mock_response = MagicMock()
            mock_response.content = "The file contains dummy content."
            mock_llm_instance.invoke.return_value = mock_response

            brain = BotBrain(history_file=self.history_file)
            response = brain.process_file_query("dummy.md", "What is inside?")

            self.assertEqual(response, "The file contains dummy content.")

            # Verify that invoke was called with the file content in the prompt
            args, _ = mock_llm_instance.invoke.call_args
            messages = args[0]
            # Check if messages contains the system prompt with file content
            found_content = False
            for role, content in messages:
                if role == "system" and "dummy file content" in content:
                    found_content = True
            self.assertTrue(found_content)

        finally:
            if os.path.exists("dummy.md"):
                os.remove("dummy.md")

if __name__ == "__main__":
    unittest.main()
