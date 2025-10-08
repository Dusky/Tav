"""
Prompt assembly from character cards and chat history.

This module builds complete prompts ready for the AI by combining:
- Character description, personality, scenario
- Example messages
- Chat history
- System prompts and instructions

All text is processed through macro replacement to substitute {{char}}
and {{user}} with actual names.

Classes:
    PromptBuilder: Main class for assembling prompts
"""

from typing import Optional
from tavern_cli.models.character import CharacterCard
from tavern_cli.models.message import Message
from tavern_cli.models.lorebook import WorldInfoBook
from tavern_cli.prompt.macros import replace_macros, replace_in_messages
from tavern_cli.prompt import lorebook as lorebook_utils


class PromptBuilder:
    """
    Assembles prompts from character cards and chat history.

    This class takes a character card and chat history and builds a list
    of messages in OpenAI format, ready to send to the API. It handles:
    - System prompt construction from character data
    - Example message formatting
    - Chat history conversion
    - Macro replacement
    - Post-history instructions

    Attributes:
        character: CharacterCard instance
        user_name: User's display name
        lorebook: Optional WorldInfoBook for context injection
        active_lorebook_entries: List of currently activated lorebook entries

    Example:
        >>> builder = PromptBuilder(character_card, "You")
        >>> messages_list = [msg1, msg2, msg3]
        >>> prompt = builder.build_messages(messages_list)
        >>> # prompt is ready to send to OpenAI API
    """

    def __init__(
        self,
        character: CharacterCard,
        user_name: str,
        lorebook: Optional[WorldInfoBook] = None
    ):
        """
        Initialize the prompt builder.

        Args:
            character: CharacterCard instance
            user_name: User's display name for macro replacement
            lorebook: Optional WorldInfoBook for dynamic context injection
        """
        self.character = character
        self.user_name = user_name
        self.lorebook = lorebook
        self.active_lorebook_entries = []  # Track activated entries

    def build_system_prompt(self) -> str:
        """
        Build the system prompt from character card data.

        Combines description, personality, and scenario into a cohesive
        system prompt. If the character has a custom system_prompt field,
        it can override or augment the default construction.

        Returns:
            Complete system prompt with macros replaced

        Example:
            >>> builder.build_system_prompt()
            'Alice is a skilled wizard with long silver hair...\\n\\n
            Personality: Wise, patient, curious...\\n\\n
            Scenario: You meet Alice in the grand library...'
        """
        char_data = self.character.data

        # Start with description
        prompt_parts = []

        if char_data.description:
            prompt_parts.append(char_data.description)

        # Add personality
        if char_data.personality:
            prompt_parts.append(f"Personality: {char_data.personality}")

        # Add scenario
        if char_data.scenario:
            prompt_parts.append(f"Scenario: {char_data.scenario}")

        # Join all parts with double newlines
        base_prompt = "\n\n".join(prompt_parts)

        # Check if character has custom system_prompt override
        if char_data.system_prompt:
            # If system_prompt contains {{original}}, replace it with base_prompt
            if "{{original}}" in char_data.system_prompt:
                final_prompt = char_data.system_prompt.replace("{{original}}", base_prompt)
            else:
                # Otherwise, use system_prompt as complete replacement
                final_prompt = char_data.system_prompt
        else:
            # Use base prompt
            final_prompt = base_prompt

        # Replace macros
        return replace_macros(final_prompt, char_data.name, self.user_name)

    def format_example_messages(self) -> Optional[str]:
        """
        Format the character's example messages for inclusion in context.

        Converts the mes_example field into a readable format showing
        example conversation exchanges between user and character.

        Returns:
            Formatted example messages, or None if no examples exist

        Example:
            >>> builder.format_example_messages()
            'Example dialogue:\\nYou: Can you teach me magic?\\n
            Alice: Magic isn\\'t something one simply teaches...'
        """
        char_data = self.character.data

        # Check if examples exist
        if not char_data.mes_example or not char_data.mes_example.strip():
            return None

        # Add header
        formatted = f"Example dialogue:\n{char_data.mes_example}"

        # Replace macros
        return replace_macros(formatted, char_data.name, self.user_name)

    def build_messages(
        self,
        chat_history: list[Message],
        include_examples: bool = True,
        model: str = "gpt-4"
    ) -> list[dict[str, str]]:
        """
        Build complete message list for API request.

        Constructs a list of messages in OpenAI format from the character
        card and chat history. The structure is:
        1. System prompt (character description, personality, scenario)
        2. Lorebook entries (if lorebook is loaded and entries match)
        3. Example messages (if include_examples=True)
        4. Chat history (converted to user/assistant messages)
        5. Post-history instructions (if character has them)

        Args:
            chat_history: List of Message objects from the conversation
            include_examples: Whether to include example messages (default: True)
            model: Model name for token counting (default: "gpt-4")

        Returns:
            List of message dicts ready for OpenAI API

        Example:
            >>> messages = builder.build_messages(chat_history)
            >>> messages[0]["role"]
            'system'
            >>> messages[1]["role"]
            'user'
        """
        api_messages = []

        # 1. Add system prompt
        system_prompt = self.build_system_prompt()
        api_messages.append({
            "role": "system",
            "content": system_prompt
        })

        # 2. Process lorebook if available
        if self.lorebook and chat_history:
            # Build scan buffer from recent messages
            scan_buffer = lorebook_utils.build_scan_buffer(
                chat_history,
                scan_depth=self.lorebook.scan_depth
            )

            # Find matching entries
            enabled_entries = self.lorebook.get_enabled_entries()
            activated_entries = lorebook_utils.match_entries(
                scan_buffer,
                enabled_entries,
                token_budget=self.lorebook.token_budget,
                model=model
            )

            # Store activated entries for UI display
            self.active_lorebook_entries = activated_entries

            # Format and inject lorebook entries
            if activated_entries:
                lorebook_text = lorebook_utils.format_lorebook_entries(activated_entries)

                api_messages.append({
                    "role": "system",
                    "content": f"World Information:\n{lorebook_text}"
                })

        # 3. Add example messages if enabled and they exist
        if include_examples:
            examples = self.format_example_messages()
            if examples:
                # Examples go in a system message after lorebook
                api_messages.append({
                    "role": "system",
                    "content": examples
                })

        # 4. Convert chat history to API format
        for message in chat_history:
            # Get the active swipe text
            message_text = message.get_active_swipe()

            # Replace macros in message text
            processed_text = replace_macros(
                message_text,
                self.character.data.name,
                self.user_name
            )

            # Determine role based on is_user flag
            role = "user" if message.is_user else "assistant"

            api_messages.append({
                "role": role,
                "content": processed_text
            })

        # 5. Add post-history instructions if character has them
        if self.character.data.post_history_instructions:
            instructions = replace_macros(
                self.character.data.post_history_instructions,
                self.character.data.name,
                self.user_name
            )

            # Post-history instructions go in a system message at the end
            api_messages.append({
                "role": "system",
                "content": instructions
            })

        return api_messages

    def get_active_lorebook_count(self) -> int:
        """
        Get the number of currently active lorebook entries.

        Returns:
            Count of activated lorebook entries from last build_messages call

        Example:
            >>> builder.build_messages(chat_history)
            >>> count = builder.get_active_lorebook_count()
            >>> print(f"WI: {count} active")
        """
        return len(self.active_lorebook_entries)

    def build_first_message(self, greeting_index: int = 0) -> str:
        """
        Get the character's first message with macros replaced.

        Retrieves either the default first message or an alternate greeting
        and replaces macros.

        Args:
            greeting_index: Index of greeting to use (0 = default)

        Returns:
            First message text with macros replaced

        Example:
            >>> builder.build_first_message()
            'Ah, a visitor! It\\'s been quite some time...'
            >>> builder.build_first_message(1)  # Alternate greeting
            'You\\'ve summoned me at quite the inconvenient time...'
        """
        # Get the greeting from character card
        greeting = self.character.get_first_message(greeting_index)

        # Replace macros
        return replace_macros(greeting, self.character.data.name, self.user_name)

    def get_available_greetings(self) -> list[str]:
        """
        Get all available greetings with macros replaced.

        Returns:
            List of all greeting messages (first_mes + alternate_greetings)

        Example:
            >>> greetings = builder.get_available_greetings()
            >>> len(greetings)
            3  # 1 default + 2 alternates
        """
        greetings = []

        # Add default first message
        first_mes = replace_macros(
            self.character.data.first_mes,
            self.character.data.name,
            self.user_name
        )
        greetings.append(first_mes)

        # Add alternate greetings
        for alt_greeting in self.character.data.alternate_greetings:
            processed = replace_macros(
                alt_greeting,
                self.character.data.name,
                self.user_name
            )
            greetings.append(processed)

        return greetings
