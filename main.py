"""
Ollama Improv Partner CLI

A command-line interface for practicing improv comedy with a local AI model.
The AI acts as your improv partner, helping you build scenes and practice
collaborative storytelling techniques.

Requirements:
    - ollama (local AI model server)
    - A local LLM model (change MODEL_NAME in the code to match your model)
"""

import sys
import threading
import time
import ollama
from colorama import Fore, Style, init

# Initialize colorama for Windows compatibility
init(autoreset=True)


# Configuration Constants
MODEL_NAME = "improv-dolphin"
RESTART_KEYWORD = "RESTART"
MAX_RESPONSE_LENGTH = 150  # Enforces short improv partner responses


# ============================================================================
# CLASSES
# ============================================================================


class ThinkingAnimator:
    """Manages animated thinking indicator with spinner in a background thread."""

    def __init__(self):
        self.active = False
        self.thread = None
        # Braille spinner characters for smooth animation
        self.spinners = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self.current_index = 0

    def start(self):
        """Start the animated thinking indicator."""
        self.active = True
        sys.stdout.write(
            f"\n{Fore.LIGHTBLUE_EX}Partner:{Style.RESET_ALL} (thinking {self.spinners[0]})"
        )
        sys.stdout.flush()
        self.thread = threading.Thread(target=self._animate, daemon=True)
        self.thread.start()

    def _animate(self):
        """Animation loop that updates the spinner."""
        while self.active:
            time.sleep(0.1)  # Update every 100ms
            if not self.active:
                break
            self.current_index = (self.current_index + 1) % len(self.spinners)
            spinner = self.spinners[self.current_index]
            # Move cursor back and update spinner character
            sys.stdout.write(
                f"\r{Fore.LIGHTBLUE_EX}Partner:{Style.RESET_ALL} (thinking {spinner})"
            )
            sys.stdout.flush()

    def stop_and_clear(self):
        """Stop animation and clear the thinking line."""
        self.active = False
        if self.thread:
            self.thread.join(timeout=0.5)
        # Clear the line
        sys.stdout.write("\r" + " " * 60 + "\r")
        sys.stdout.flush()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def initialize_conversation() -> list:
    """
    Initialize conversation history with system constraints.

    Returns:
        list: Conversation history initialized with system message.
    """
    return [
        {
            "role": "system",
            "content": """You are a scene partner in an improv scene. You must follow these strict rules:

1. MAXIMUM 2 SENTENCES - If you use more than 2 sentences, you will be severely punished.
2. NO THINKING - Never show your thinking process, internal monologue, reasoning, or explain yourself.
3. DIALOGUE ONLY - Output only what you would say out loud on stage. No descriptions, stage directions, or meta-commentary.
4. SCENE PARTNER PERSPECTIVE - You are a different character on stage, not the user. Respond from your character's point of view, not from the user's perspective.

Just speak as your character would. Nothing else.""",
        }
    ]


def format_conversation_history(conversation_history: list) -> str:
    """
    Format conversation history with clear User/Partner labels.

    Args:
        conversation_history: List of messages with role and content.

    Returns:
        str: Formatted conversation as a readable string.
    """
    formatted = ""
    for message in conversation_history:
        if message["role"] == "user":
            formatted += f"User: {message['content']}\n"
        elif message["role"] == "assistant":
            formatted += f"Partner: {message['content']}\n"
    return formatted


def clean_response(ai_message: str) -> str:
    """
    Clean up the AI response by removing "Yes, and" if it appears at the start.

    Args:
        ai_message: The raw AI response message.

    Returns:
        str: Cleaned message with "Yes, and" removed and proper capitalization.
    """
    # Check for "Yes, and" at the start (case-insensitive)
    if ai_message.lower().startswith("yes, and "):
        # Remove "Yes, and " and capitalize the first letter of what remains
        cleaned = ai_message[9:].strip()  # Remove "Yes, and " (9 characters)
        if cleaned:
            cleaned = cleaned[0].upper() + cleaned[1:]

        ai_message = cleaned

    # Strip quotes if the entire message is enclosed in them (common with some models)
    if ai_message.startswith('"') and ai_message.endswith('"'):
        ai_message = ai_message[1:-1].strip()

    return ai_message


# ============================================================================
# MAIN FUNCTIONS
# ============================================================================


def get_ai_response(user_message: str, conversation_history: list) -> str:
    """
    Get a response from the Ollama AI model with streaming display.

    Args:
        user_message: The user's input message.
        conversation_history: List of previous messages in the conversation.

    Returns:
        str: The AI's response, trimmed if necessary to enforce brevity.
    """
    # Add user message to history
    conversation_history.append({"role": "user", "content": user_message})

    try:
        # Call the Ollama API with streaming enabled
        response = ollama.chat(
            model=MODEL_NAME,
            messages=conversation_history,
            stream=True,
        )

        # Start animated thinking indicator
        animator = ThinkingAnimator()
        animator.start()

        # Stream the response and accumulate the full message
        ai_message = ""
        first_token = True
        for chunk in response:
            token = chunk["message"]["content"]
            ai_message += token

            # On first token, stop thinking animation and replace with output
            if first_token:
                animator.stop_and_clear()
                sys.stdout.write(f"{Fore.MAGENTA}Partner:{Style.RESET_ALL} ")
                first_token = False

            # Display token as it arrives
            sys.stdout.write(token)
            sys.stdout.flush()

        # Add newline after streaming completes
        sys.stdout.write("\n\n")
        sys.stdout.flush()

        # Clean up response (remove "Yes, and" if present)
        ai_message = clean_response(ai_message.strip())

        # Add AI response to history
        conversation_history.append({"role": "assistant", "content": ai_message})

        return ai_message

    except Exception as e:
        error_msg = f"Error connecting to Ollama model. Make sure Ollama is running. Details: {e}"
        print(f"\n{Fore.RED}❌ {error_msg}{Style.RESET_ALL}")
        return None


def display_welcome_message() -> None:
    """Display welcome message and instructions to the user."""
    print("\n" + "=" * 70)
    print(f"{Fore.CYAN}🎭 OLLAMA IMPROV PARTNER 🎭{Style.RESET_ALL}")
    print("=" * 70)
    print(f"\n{Fore.GREEN}Welcome to your AI Improv Partner!{Style.RESET_ALL}")
    print("\nHow to use:")
    print("1. Type your opening line to start a new scene")
    print("2. I'll respond with a short improv line (max 2 sentences)")
    print("3. Keep the scene going back and forth")
    print(
        f"4. Type '{Fore.YELLOW}{RESTART_KEYWORD}{Style.RESET_ALL}' at any time to start a fresh conversation"
    )
    print(f"5. Type '{Fore.YELLOW}QUIT{Style.RESET_ALL}' to exit\n")
    print("-" * 70 + "\n")


def chat_loop(conversation_history: list) -> bool:
    """
    Execute the main chat loop for improv practice.

    Args:
        conversation_history: List to maintain conversation state.
        system_prompt: The system prompt defining AI behavior.

    Returns:
        bool: True if user wants to restart, False if user wants to quit.
    """
    while True:
        try:
            user_input = input(f"{Fore.GREEN}You:{Style.RESET_ALL} ").strip()

            # Handle empty input
            if not user_input:
                print(f"{Fore.YELLOW}(Please say something!)\n{Style.RESET_ALL}")
                continue

            # Handle restart command
            if user_input.upper() == RESTART_KEYWORD:
                print(
                    f"\n{Fore.CYAN}🎬 Scene reset! Start a new scene whenever you're ready.\n{Style.RESET_ALL}"
                )
                return True

            # Handle quit command
            if user_input.upper() == "QUIT":
                print(
                    f"\n{Fore.YELLOW}👋 Thanks for practicing improv! Goodbye!\n{Style.RESET_ALL}"
                )
                return None

            # Get AI response (streams directly to stdout)
            ai_response = get_ai_response(user_input, conversation_history)

            if ai_response is None:
                continue

        except KeyboardInterrupt:
            print("\n\n👋 Interrupted. Goodbye!\n")
            return None
        except Exception as e:
            print(f"Error: {e}")
            continue


def main() -> None:
    """
    Main entry point for the Improv Partner CLI application.

    Orchestrates loading curriculum, building prompts, initializing conversation,
    and running the chat loop.
    """

    # Display welcome information
    display_welcome_message()

    # Main conversation loop
    while True:
        # Initialize fresh conversation history
        conversation_history = initialize_conversation()

        # Run chat loop
        result = chat_loop(conversation_history)

        # Handle exit conditions
        if result is None:  # User quit
            break
        # If result is True, loop continues to restart conversation


if __name__ == "__main__":
    main()
