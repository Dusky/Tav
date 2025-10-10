"""
Terminal user interface using Textual.

This module provides the main TUI application for chatting with AI characters.
It displays the chat history, input field, and handles user interactions.

Classes:
    ChatApp: Main Textual application
"""

from pathlib import Path
from typing import Optional
from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Header, Footer, Static
from textual.binding import Binding
from textual.command import Provider, Hit
from textual import events
from functools import partial

from tavern_cli.models.character import CharacterCard
from tavern_cli.models.message import Message, ChatMetadata
from tavern_cli.models.lorebook import WorldInfoBook
from tavern_cli.storage import chats, config, lorebooks
from tavern_cli.api.base import APIError, APIProvider
from tavern_cli.api.factory import create_provider
from tavern_cli.prompt.builder import PromptBuilder
from tavern_cli.ui.widgets import ChatDisplay, StatusBar, EnhancedInput
from tavern_cli.ui.help_screen import HelpScreen
from tavern_cli.ui.model_selector import ModelSelector
from tavern_cli.ui.character_editor import CharacterEditor
from tavern_cli.ui.api_manager import APIManagerScreen
from tavern_cli.ui.prompt_manager import PromptManagerScreen
from tavern_cli.ui.chat_history import ChatHistoryScreen
from tavern_cli.ui.search_screen import SearchScreen
from tavern_cli.api.model_cache import get_global_cache
from tavern_cli.api.model_fetcher import ModelFetchError
from tavern_cli.utils.commands import CommandRegistry, CommandContext
from tavern_cli.utils.tokenizers import count_messages_tokens, estimate_token_limit


class ModelCommands(Provider):
    """Command provider for model selection via command palette."""

    async def search(self, query: str):
        """Search for model-related commands."""
        matcher = self.matcher(query)

        commands = [
            ("API & Model Manager", self.app.action_api_manager, "Open API & Model Manager (F2)"),
            ("Select Model", self.app.show_model_selector, "Open interactive model selector"),
            ("List Models", self._list_models, "Show available models in chat"),
            ("Refresh Models", self._refresh_models, "Force refresh model list from API"),
        ]

        for label, callback, help_text in commands:
            score = matcher.match(label)
            if score > 0:
                yield Hit(
                    score,
                    matcher.highlight(label),
                    callback,
                    help=help_text
                )

    async def _list_models(self):
        """Show models list in chat."""
        # Execute the /models command
        await self.app._handle_command("/models")

    async def _refresh_models(self):
        """Refresh models."""
        await self.app._handle_command("/refresh-models")


class CharacterCommands(Provider):
    """Command provider for character editing via command palette."""

    async def search(self, query: str):
        """Search for character-related commands."""
        matcher = self.matcher(query)

        commands = [
            ("Edit Character", self.app.show_character_editor, "Edit current character card"),
            ("Export Character as JSON", self._export_json, "Export character as JSON file"),
            ("Export Character as PNG", self._export_png, "Export character as PNG file"),
        ]

        for label, callback, help_text in commands:
            score = matcher.match(label)
            if score > 0:
                yield Hit(
                    score,
                    matcher.highlight(label),
                    callback,
                    help=help_text
                )

    async def _export_json(self):
        """Export character as JSON."""
        await self.app._handle_command("/export-char json")

    async def _export_png(self):
        """Export character as PNG."""
        await self.app._handle_command("/export-char png")


class PromptCommands(Provider):
    """Command provider for prompt management via command palette."""

    async def search(self, query: str):
        """Search for prompt-related commands."""
        matcher = self.matcher(query)

        commands = [
            ("Prompt Manager", self.app.action_prompt_manager, "Open Prompt Manager (F3)"),
            ("List Prompt Pieces", self._list_prompts, "Show all prompt pieces"),
            ("Preview Prompt", self._preview_prompt, "Preview assembled prompt"),
            ("Toggle Prompt Piece", self._toggle_piece, "Toggle a prompt piece on/off"),
            ("Load Prompt Preset", self._load_preset, "Load a prompt preset"),
        ]

        for label, callback, help_text in commands:
            score = matcher.match(label)
            if score > 0:
                yield Hit(
                    score,
                    matcher.highlight(label),
                    callback,
                    help=help_text
                )

    async def _list_prompts(self):
        """List prompt pieces."""
        await self.app._handle_command("/prompts")

    async def _preview_prompt(self):
        """Preview prompt."""
        await self.app._handle_command("/preview")

    async def _toggle_piece(self):
        """Toggle a prompt piece (would need input)."""
        await self.app._handle_command("/prompts")

    async def _load_preset(self):
        """Load a preset (would need selection)."""
        await self.app._handle_command("/prompts list-presets")


class SamplingCommands(Provider):
    """Command provider for sampling parameter management via command palette."""

    async def search(self, query: str):
        """Search for sampling-related commands."""
        matcher = self.matcher(query)

        commands = [
            ("View Sampling Settings", self._view_settings, "Show current sampling parameters"),
            ("Load Sampling Preset - Creative", self._preset_creative, "High creativity (temp 1.1)"),
            ("Load Sampling Preset - Balanced", self._preset_balanced, "Balanced settings (temp 0.9)"),
            ("Load Sampling Preset - Precise", self._preset_precise, "Focused responses (temp 0.7)"),
            ("Load Sampling Preset - Deterministic", self._preset_deterministic, "Consistent output (temp 0.1)"),
        ]

        for label, callback, help_text in commands:
            score = matcher.match(label)
            if score > 0:
                yield Hit(
                    score,
                    matcher.highlight(label),
                    callback,
                    help=help_text
                )

    async def _view_settings(self):
        """View sampling settings."""
        await self.app._handle_command("/sampling")

    async def _preset_creative(self):
        """Load creative preset."""
        await self.app._handle_command("/sampling preset creative")

    async def _preset_balanced(self):
        """Load balanced preset."""
        await self.app._handle_command("/sampling preset balanced")

    async def _preset_precise(self):
        """Load precise preset."""
        await self.app._handle_command("/sampling preset precise")

    async def _preset_deterministic(self):
        """Load deterministic preset."""
        await self.app._handle_command("/sampling preset deterministic")


class GeneralCommands(Provider):
    """Command provider for general app commands via command palette."""

    async def search(self, query: str):
        """Search for general app commands."""
        matcher = self.matcher(query)

        commands = [
            ("Help", self.app.action_help, "Show help screen (F1)"),
            ("Clear Chat", self._clear_chat, "Start fresh chat (saves current)"),
            ("Export Chat", self._export_chat, "Export chat to file"),
            ("Show Statistics", self._show_stats, "Show token usage statistics"),
            ("Change Theme", self._change_theme, "List and change themes"),
        ]

        for label, callback, help_text in commands:
            score = matcher.match(label)
            if score > 0:
                yield Hit(
                    score,
                    matcher.highlight(label),
                    callback,
                    help=help_text
                )

    async def _clear_chat(self):
        """Clear chat."""
        await self.app._handle_command("/clear")

    async def _export_chat(self):
        """Export chat."""
        await self.app._handle_command("/export markdown")

    async def _show_stats(self):
        """Show statistics."""
        await self.app._handle_command("/stats")

    async def _change_theme(self):
        """Show themes."""
        await self.app._handle_command("/themes")


class ChatApp(App):
    """
    Main chat application using Textual.

    This is the primary TUI for Tav. It displays the chat history,
    accepts user input, and streams AI responses in real-time.

    Attributes:
        character: CharacterCard instance for the current chat
        chat_file_path: Path to the JSONL chat file
        messages: List of Message objects (chat history)
        metadata: ChatMetadata for the current chat
        settings: Application settings
        api_provider: OpenAI API provider instance
        prompt_builder: PromptBuilder for assembling prompts
        is_generating: Flag indicating if AI is currently responding

    Bindings:
        ctrl+c: Quit the application
        ctrl+r: Regenerate last AI response
        enter: Send message (when in input field)
    """

    CSS = """
    #chat-display {
        height: 1fr;
        border: solid $accent;
    }

    #input-container {
        height: auto;
        padding: 1;
    }

    #message-input {
        width: 1fr;
        height: auto;
        max-height: 10;
        min-height: 3;
    }

    #status-bar {
        background: $panel;
        color: $text;
        padding: 0 1;
        height: 1;
    }
    """

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit"),
        Binding("ctrl+r", "regenerate", "Regenerate", show=False),
        Binding("left", "previous_swipe", "Previous Swipe", show=False),
        Binding("right", "next_swipe", "Next Swipe", show=False),
        Binding("ctrl+n", "new_swipe", "New Swipe", show=False),
        Binding("ctrl+f", "search", "Search", show=False),
        Binding("f1", "help", "Help", show=True),
        Binding("f2", "api_manager", "API Manager", show=True),
        Binding("f3", "prompt_manager", "Prompt Manager", show=True),
        Binding("f4", "sampling_info", "Sampling", show=True),
        Binding("f6", "chat_history", "Chat History", show=True),
    ]

    # Add command providers for Ctrl+P palette
    COMMANDS = App.COMMANDS | {
        ModelCommands,
        CharacterCommands,
        PromptCommands,
        SamplingCommands,
        GeneralCommands
    }

    def __init__(
        self,
        character: CharacterCard,
        character_path: Path,
        chat_file_path: Path,
        metadata: Optional[ChatMetadata] = None,
        initial_messages: Optional[list[Message]] = None
    ):
        """
        Initialize the chat application.

        Args:
            character: CharacterCard for this chat
            character_path: Path to character PNG file
            chat_file_path: Path to the JSONL chat file
            metadata: Optional ChatMetadata (created if None)
            initial_messages: Optional list of existing messages
        """
        super().__init__()

        self.character = character
        self.character_path = character_path
        self.chat_file_path = chat_file_path
        self.messages = initial_messages or []
        self.is_generating = False
        self.messages_since_save = 0  # Track unsaved messages

        # Load settings
        self.settings = config.load_settings()

        # Create metadata if not provided
        if metadata is None:
            self.metadata = ChatMetadata.create_new(
                self.settings.user_name,
                character.data.name
            )
        else:
            self.metadata = metadata

        # Initialize API provider using factory
        self.api_provider = self._create_provider()

        # Initialize command registry
        self.command_registry = CommandRegistry()

        # Load embedded lorebook from character if available
        self.lorebook = lorebooks.load_embedded_lorebook(character)

        # Initialize prompt builder with lorebook
        self.prompt_builder = PromptBuilder(
            character,
            self.settings.user_name,
            self.lorebook
        )

    def _create_provider(self) -> APIProvider:
        """
        Create API provider from settings.

        Returns:
            Configured APIProvider instance

        Raises:
            ValueError: If provider config is invalid
        """
        api_key = self.settings.api.get_api_key()
        if not api_key and self.settings.api.provider != "compatible":
            raise ValueError(
                f"No API key configured for {self.settings.api.provider}. "
                f"Set the appropriate environment variable or configure in settings.yaml"
            )

        return create_provider(self.settings.api, self.settings.generation)

    async def _reload_theme(self) -> None:
        """
        Reload and apply the theme from settings.

        This allows instant theme switching without app restart.
        """
        # Reload settings to get the new theme
        self.settings = config.load_settings()

        # Apply the theme using Textual's built-in system (validate first)
        if self.settings.theme in self.available_themes:
            self.theme = self.settings.theme
        else:
            self.theme = "textual-dark"

    def compose(self) -> ComposeResult:
        """
        Create the UI layout.

        Returns:
            Generator yielding UI components
        """
        yield Header()

        # Status bar with real-time token tracking
        token_limit = estimate_token_limit(self.settings.api.model)
        yield StatusBar(
            provider=self.api_provider.name,
            model=self.settings.api.model,
            tokens_max=token_limit,
            show_time=True
        )

        # Chat display area
        yield ChatDisplay(id="chat-display")

        # Input area
        with Container(id="input-container"):
            yield EnhancedInput(id="message-input")

        yield Footer()

    async def on_mount(self) -> None:
        """
        Called when the app is mounted.

        Displays existing chat history or shows the character's first message
        if this is a new chat.
        """
        # Set theme from settings (validate it's a Textual theme)
        if self.settings.theme in self.available_themes:
            self.theme = self.settings.theme
        else:
            # Fall back to textual-dark if saved theme is invalid
            self.theme = "textual-dark"
            # Update settings to valid theme
            self.settings.theme = "textual-dark"
            config.save_settings(self.settings)

        chat_display = self.query_one("#chat-display", ChatDisplay)

        # Display existing messages
        if self.messages:
            # Set all messages in the ChatDisplay
            chat_display.messages = self.messages.copy()
            chat_display.refresh_display()
        else:
            # New chat - show first message
            first_message_text = self.prompt_builder.build_first_message()

            # Create and save first message
            first_message = Message.create_character_message(
                self.character.data.name,
                first_message_text,
                {"api": self.settings.api.provider, "model": self.settings.api.model}
            )

            self.messages.append(first_message)
            chat_display.add_message(first_message)

            # Save to file
            await self._save_current_state()

        # Update status bar with swipe info and tokens
        self._update_status_bar()
        self._update_token_count()

        # Focus the input field
        message_input = self.query_one("#message-input", EnhancedInput)
        message_input.focus()

        # Start autosave timer (every 60 seconds)
        self.set_interval(60.0, self._autosave)

    async def on_enhanced_input_submitted(self, event: EnhancedInput.Submitted) -> None:
        """
        Handle user submitting a message.

        Args:
            event: Input submission event from EnhancedInput
        """
        # Don't process if currently generating
        if self.is_generating:
            return

        # Get message text (already stripped by EnhancedInput)
        user_text = event.value

        # Ignore empty messages (shouldn't happen, but be safe)
        if not user_text:
            return

        # Check if this is a slash command
        if user_text.startswith('/'):
            await self._handle_command(user_text)
            return

        # Create user message
        user_message = Message.create_user_message(
            self.settings.user_name,
            user_text
        )

        # Add to history and display
        self.messages.append(user_message)

        chat_display = self.query_one("#chat-display", ChatDisplay)
        chat_display.add_message(user_message)

        # Save user message
        await chats.save_message(self.chat_file_path, user_message)
        self.messages_since_save += 1

        # Show typing indicator
        chat_display = self.query_one("#chat-display", ChatDisplay)
        chat_display.show_typing_indicator(self.character.data.name)

        # Generate AI response
        await self._generate_response()

    async def _handle_command(self, command_str: str) -> None:
        """
        Handle a slash command.

        Args:
            command_str: The command string (e.g., "/provider openai")
        """
        # Create command context with full access
        context = CommandContext(
            settings=self.settings,
            current_provider=self.api_provider,
            update_provider_callback=self._update_provider,
            update_status_callback=self._update_status_bar,
            messages=self.messages,
            character=self.character,
            character_path=self.character_path,
            metadata=self.metadata,
            regenerate_callback=self._generate_response,
            clear_chat_callback=self._clear_chat,
            reload_theme_callback=self._reload_theme,
            show_model_selector_callback=self.show_model_selector,
            show_character_editor_callback=self.show_character_editor,
            show_api_manager_callback=self.action_api_manager,
            show_prompt_manager_callback=self.action_prompt_manager
        )

        # Execute command
        result = await self.command_registry.execute(command_str, context)

        # Display result as a system message in chat
        chat_display = self.query_one("#chat-display", ChatDisplay)

        # Create a system-style message for the command result
        system_message = Message.create_user_message(
            "System",
            result
        )
        chat_display.add_message(system_message)

        # Update token count after command
        self._update_token_count()

    def _update_provider(self, new_provider: APIProvider) -> None:
        """
        Update the API provider.

        Args:
            new_provider: New provider instance
        """
        self.api_provider = new_provider
        self._update_status_bar()

    async def _generate_response(self, as_swipe: bool = False) -> None:
        """
        Generate an AI response to the conversation.

        Builds the prompt from chat history, streams the response from
        the API, and saves the result.

        Args:
            as_swipe: If True, add as new swipe to last message instead of new message
        """
        self.is_generating = True
        chat_display = self.query_one("#chat-display", ChatDisplay)

        try:
            # Build prompt from chat history
            # If generating swipe, exclude the last AI message from prompt
            messages_for_prompt = self.messages[:-1] if as_swipe else self.messages

            api_messages = self.prompt_builder.build_messages(
                messages_for_prompt,
                include_examples=self.settings.context.use_example_messages,
                model=self.settings.api.model
            )

            # Stream response
            response_chunks = []

            async for chunk in self.api_provider.stream_chat(api_messages):
                # Collect chunk (we'll display it after streaming completes)
                response_chunks.append(chunk)

            # Combine chunks into full response
            full_response = "".join(response_chunks)

            response_name = self.character.data.name

            if as_swipe and self.messages and not self.messages[-1].is_user:
                # Add as swipe to last message
                last_msg = self.messages[-1]
                last_msg.add_swipe(
                    full_response,
                    {
                        "api": self.settings.api.provider,
                        "model": self.settings.api.model
                    }
                )

                # Update display
                chat_display.update_last_message(last_msg)

                # Save updated message
                await self._save_current_state()

            else:
                # Create new character message
                char_message = Message.create_character_message(
                    response_name,
                    full_response,
                    {
                        "api": self.settings.api.provider,
                        "model": self.settings.api.model
                    }
                )

                # Add to history
                self.messages.append(char_message)

                # Add to display
                chat_display.add_message(char_message)

                # Save to file
                await chats.save_message(self.chat_file_path, char_message)
                self.messages_since_save += 1

            # Hide typing indicator
            chat_display.hide_typing_indicator()

            # Update status bar and token count
            self._update_status_bar()
            self._update_token_count()

        except APIError as e:
            # Hide typing indicator on error
            chat_display = self.query_one("#chat-display", ChatDisplay)
            chat_display.hide_typing_indicator()

            # Display error to user
            self.notify(f"API Error: {e}", severity="error", timeout=5.0)
            print(f"API Error: {e}")

        except Exception as e:
            # Hide typing indicator on error
            chat_display = self.query_one("#chat-display", ChatDisplay)
            chat_display.hide_typing_indicator()

            # Display error in UI
            self.notify(f"Unexpected error: {e}", severity="error", timeout=5.0)
            print(f"Unexpected error: {e}")

            # Print full traceback for debugging
            import traceback
            traceback.print_exc()

        finally:
            self.is_generating = False

    async def _save_current_state(self) -> None:
        """
        Save the current chat state to file.

        Creates a new chat file if it doesn't exist, or updates an existing one.
        """
        try:
            # Check if file exists
            if not self.chat_file_path.exists():
                # Create new chat file with metadata
                await chats.create_new_chat(
                    self.chat_file_path,
                    self.metadata.user_name,
                    self.metadata.character_name
                )

            # Update entire chat file
            await chats.update_chat_file(
                self.chat_file_path,
                self.metadata,
                self.messages
            )

            # Reset unsaved message counter
            self.messages_since_save = 0

        except Exception as e:
            # Log error but don't crash
            print(f"Failed to save chat: {e}")

    async def _autosave(self) -> None:
        """
        Periodic autosave callback.

        Saves chat state if there are unsaved messages.
        """
        if self.messages_since_save > 0:
            await self._save_current_state()
            # Don't notify for autosaves - they're automatic

    def _update_status_bar(self) -> None:
        """
        Update the status bar with current state.

        Updates provider, model, lorebook status, and swipe info.
        """
        status_bar = self.query_one(StatusBar)

        # Update provider info
        token_limit = estimate_token_limit(self.settings.api.model)
        status_bar.update_provider(
            self.api_provider.name,
            self.settings.api.model,
            token_limit
        )

        # Update lorebook count
        if self.lorebook:
            active_count = self.prompt_builder.get_active_lorebook_count()
            status_bar.update_lorebook(active_count)

        # Update swipe info if last message has multiple swipes
        if self.messages and not self.messages[-1].is_user:
            last_msg = self.messages[-1]
            swipe_count = last_msg.get_swipe_count()
            if swipe_count > 1:
                swipe_num = last_msg.swipe_id + 1
                status_bar.update_swipe_info(swipe_num, swipe_count)
            else:
                status_bar.update_swipe_info(0, 0)
        else:
            status_bar.update_swipe_info(0, 0)

    def _update_token_count(self) -> None:
        """
        Update token count in status bar.

        Counts tokens in current conversation and updates the status bar.
        Also shows warning if approaching context limit.
        """
        if not self.messages:
            return

        try:
            # Build API messages
            api_messages = []
            for msg in self.messages:
                api_messages.append({
                    "role": "user" if msg.is_user else "assistant",
                    "content": msg.get_text()
                })

            # Count tokens
            token_count = count_messages_tokens(api_messages, self.settings.api.model)

            # Update status bar
            status_bar = self.query_one(StatusBar)
            status_bar.update_tokens(token_count)

            # TODO: Show warning if > 80%
            # if status_bar.is_token_warning():
            #     Show warning toast

        except Exception:
            # Silently fail if token counting errors
            pass

    async def _clear_chat(self) -> None:
        """
        Clear current chat and start fresh.

        Saves current chat and creates a new one with the same character.
        """
        # Save current state
        await self._save_current_state()

        # Clear messages
        self.messages = []

        # Create new chat metadata
        self.metadata = ChatMetadata.create_new(
            self.settings.user_name,
            self.character.data.name
        )

        # Clear display
        chat_display = self.query_one("#chat-display", ChatDisplay)
        chat_display.messages = []
        chat_display.refresh_display()

        # Add first message
        first_message_text = self.prompt_builder.build_first_message()
        first_message = Message.create_character_message(
            self.character.data.name,
            first_message_text,
            {"api": self.settings.api.provider, "model": self.settings.api.model}
        )

        self.messages.append(first_message)
        chat_display.add_message(first_message)

        # Save new chat
        await self._save_current_state()

        # Update displays
        self._update_status_bar()
        self._update_token_count()

    async def action_regenerate(self) -> None:
        """
        Regenerate the last AI response.

        Removes the last character message and generates a new one.
        """
        # Don't regenerate if currently generating
        if self.is_generating:
            return

        # Check if there are any messages
        if not self.messages:
            return

        # Check if last message is from character
        if self.messages[-1].is_user:
            return

        # Remove last message
        self.messages.pop()

        # Refresh display
        chat_display = self.query_one("#chat-display", ChatDisplay)
        chat_display.messages = self.messages.copy()
        chat_display.refresh_display()

        # Generate new response
        await self._generate_response()

    async def action_next_swipe(self) -> None:
        """
        Navigate to the next swipe of the last AI message.
        """
        # Don't navigate if currently generating
        if self.is_generating:
            return

        # Check if there's a last message and it's from AI
        if not self.messages or self.messages[-1].is_user:
            return

        last_msg = self.messages[-1]

        # Try to move to next swipe
        if last_msg.next_swipe():
            # Update display
            chat_display = self.query_one("#chat-display", ChatDisplay)
            chat_display.update_last_message(last_msg)

            # Update status bar and tokens
            self._update_status_bar()
            self._update_token_count()

            # Save state
            await self._save_current_state()

    async def action_previous_swipe(self) -> None:
        """
        Navigate to the previous swipe of the last AI message.
        """
        # Don't navigate if currently generating
        if self.is_generating:
            return

        # Check if there's a last message and it's from AI
        if not self.messages or self.messages[-1].is_user:
            return

        last_msg = self.messages[-1]

        # Try to move to previous swipe
        if last_msg.previous_swipe():
            # Update display
            chat_display = self.query_one("#chat-display", ChatDisplay)
            chat_display.update_last_message(last_msg)

            # Update status bar and tokens
            self._update_status_bar()
            self._update_token_count()

            # Save state
            await self._save_current_state()

    async def action_new_swipe(self) -> None:
        """
        Generate a new swipe (alternative response) for the last AI message.

        Only works when viewing the last AI message.
        """
        # Don't generate if currently generating
        if self.is_generating:
            return

        # Check if there's a last message and it's from AI
        if not self.messages or self.messages[-1].is_user:
            return

        # Generate new swipe
        await self._generate_response(as_swipe=True)

    async def action_help(self) -> None:
        """
        Show the help screen with all keybindings and commands.
        """
        await self.push_screen(HelpScreen())

    async def action_api_manager(self) -> None:
        """
        Show the API and model manager screen.

        Provides comprehensive interface for:
        - Switching providers
        - Browsing and selecting models
        - Configuring API keys
        - Testing connectivity
        """
        def on_save(updated_settings):
            """Callback when settings are saved."""
            self.settings = updated_settings
            # Recreate API provider with new settings
            self.api_provider = create_provider(self.settings.api, self.settings.generation)
            # Update status bar
            self._update_status_bar()
            self.notify("API settings updated successfully", severity="information")

        # Get data directory from settings
        data_dir = self.settings.get_data_path()

        await self.push_screen(
            APIManagerScreen(
                settings=self.settings,
                data_dir=data_dir,
                on_save=on_save
            )
        )

    async def action_prompt_manager(self) -> None:
        """
        Show the prompt configuration manager screen.

        Provides comprehensive interface for:
        - Enabling/disabling prompt pieces
        - Loading prompt presets
        - Previewing assembled prompts
        - Managing injection priorities
        """
        def on_save():
            """Callback when prompt configuration is saved."""
            # Reload prompt builder with new configuration
            from tavern_cli.prompt.manager import PromptManager
            manager = PromptManager()
            manager.load_config()
            self.prompt_builder.config = manager.config
            self.notify("Prompt configuration updated", severity="information")

        # Get recent messages for preview (last 5)
        sample_messages = self.messages[-5:] if len(self.messages) > 5 else self.messages

        await self.push_screen(
            PromptManagerScreen(
                character=self.character,
                sample_messages=sample_messages,
                on_save=on_save
            )
        )

    def action_sampling_info(self) -> None:
        """Show current sampling settings."""
        gen = self.settings.generation
        info_lines = [
            "Current Sampling Settings:",
            "",
            f"Temperature: {gen.temperature}",
            f"  (Controls randomness: 0.0=deterministic, 2.0=very creative)",
            "",
            f"Top-P: {gen.top_p}",
            f"  (Nucleus sampling: 0.0-1.0, lower=more focused)",
            "",
            f"Top-K: {gen.top_k}",
            f"  (Limits vocabulary: 0=disabled, higher=more variety)",
            "",
            f"Max Tokens: {gen.max_tokens}",
            f"  (Maximum response length)",
            "",
            "To change settings, use:",
            "  • /sampling preset <creative|balanced|precise|deterministic>",
            "  • /temperature <0.0-2.0>",
            "  • /top-p <0.0-1.0>",
            "  • /top-k <number>",
            "  • /max-tokens <number>",
            "",
            "Or use Ctrl+P and search for 'sampling'",
        ]

        self.notify("\n".join(info_lines), severity="information", timeout=10.0)

    async def action_chat_history(self) -> None:
        """Show chat history browser."""
        # Extract chat ID from current chat file path
        current_chat_id = self.chat_file_path.stem

        async def on_switch(chat_id: str, file_path: Path):
            """Callback when switching to a different chat."""
            await self._switch_chat(chat_id, file_path)

        await self.push_screen(
            ChatHistoryScreen(
                character_name=self.character.data.name,
                current_chat_id=current_chat_id,
                data_directory=self.data_dir,
                on_switch_callback=on_switch
            )
        )

    async def _switch_chat(self, chat_id: str, file_path: Path) -> None:
        """
        Switch to a different chat session.

        Args:
            chat_id: ID of the chat to switch to
            file_path: Path to the chat file
        """
        try:
            # Load the new chat
            metadata, messages = await chats.load_chat(file_path)

            # Update state
            self.chat_file_path = file_path
            self.messages = messages
            self.metadata = metadata

            # Refresh the display
            chat_display = self.query_one("#chat-display", ChatDisplay)
            chat_display.messages = messages
            chat_display.refresh_display()

            # Update status bar
            self._update_status_bar()
            self._update_token_count()

            self.notify(f"Switched to chat: {chat_id}", severity="information")

        except Exception as e:
            self.notify(f"Failed to switch chat: {e}", severity="error")

    async def action_search(self) -> None:
        """Open message search screen."""
        async def on_select(message_index: int):
            """Callback when user selects a search result."""
            await self._scroll_to_message(message_index)

        await self.push_screen(
            SearchScreen(
                messages=self.messages,
                on_select_callback=on_select
            )
        )

    async def _scroll_to_message(self, message_index: int) -> None:
        """
        Scroll to a specific message in the chat.

        Args:
            message_index: Index of message to scroll to
        """
        if message_index < 0 or message_index >= len(self.messages):
            return

        # Get chat display
        chat_display = self.query_one("#chat-display", ChatDisplay)

        # Refresh display to ensure message is rendered
        chat_display.messages = self.messages
        chat_display.refresh_display()

        # Scroll to the message
        # Note: We'll scroll to bottom since we can't easily get widget by index
        # This at least ensures the message is visible
        chat_display.scroll_to_bottom()

        self.notify(f"Jumped to message {message_index + 1}/{len(self.messages)}", severity="information", timeout=2.0)

    async def show_model_selector(self) -> None:
        """
        Show the model selector screen.

        Fetches available models for the current provider and displays
        them in a searchable UI. Updates the model setting when selected.
        """
        provider_name = self.settings.api.provider
        current_model = self.settings.api.model

        try:
            # Get cache instance
            cache = get_global_cache()

            # Prepare auth info based on provider
            api_key = self.settings.api.get_api_key()
            endpoint = self.settings.api.endpoint if provider_name == "compatible" else None

            # Fetch models (uses cache if available)
            models = await cache.get_or_fetch(
                provider=provider_name,
                api_key=api_key,
                endpoint=endpoint
            )

            if not models:
                # Show error in chat
                chat_display = self.query_one("#chat-display", ChatDisplay)
                error_msg = Message.create_user_message(
                    "System",
                    f"No models available for {provider_name}"
                )
                chat_display.add_message(error_msg)
                return

            # Callback for when model is selected
            def on_model_selected(model):
                if model:
                    # Update settings
                    old_model = self.settings.api.model
                    self.settings.api.model = model.id

                    # Save settings
                    config.save_settings(self.settings)

                    # Update provider with new model
                    self.api_provider = self._create_provider()

                    # Update status bar
                    self._update_status_bar()

                    # Show confirmation in chat
                    chat_display = self.query_one("#chat-display", ChatDisplay)
                    success_msg = Message.create_user_message(
                        "System",
                        f"✓ Model changed: {old_model} → {model.name}"
                    )
                    chat_display.add_message(success_msg)

            # Show model selector
            selector = ModelSelector(
                models=models,
                current_model_id=current_model,
                provider=provider_name,
                on_select=on_model_selected
            )
            await self.push_screen(selector)

        except ModelFetchError as e:
            # Show error in chat
            chat_display = self.query_one("#chat-display", ChatDisplay)
            error_msg = Message.create_user_message(
                "System",
                f"Error fetching models: {e}\n\nTry /refresh-models to retry, or check your API key."
            )
            chat_display.add_message(error_msg)

    async def show_character_editor(self) -> None:
        """
        Show the character editor screen.

        Opens a modal editor UI for the current character with tabbed
        interface for all character fields. Saves changes to the character file.
        """
        def on_character_saved(character):
            if character:
                # Character was saved, show confirmation
                chat_display = self.query_one("#chat-display", ChatDisplay)
                success_msg = Message.create_user_message(
                    "System",
                    f"✓ Character '{character.data.name}' saved successfully"
                )
                chat_display.add_message(success_msg)

                # Update character reference
                self.character = character

                # Rebuild prompt builder with updated character
                self.prompt_builder = PromptBuilder(
                    self.character,
                    self.settings.user_name,
                    self.lorebook
                )

        # Show character editor
        editor = CharacterEditor(
            character=self.character,
            character_path=self.character_path,
            on_save=on_character_saved
        )
        await self.push_screen(editor)


async def start_chat(
    character: CharacterCard,
    character_path: Path,
    chat_file_path: Path,
    metadata: Optional[ChatMetadata] = None,
    messages: Optional[list[Message]] = None
) -> None:
    """
    Start the chat TUI application.

    This is the main entry point for launching the chat interface.

    Args:
        character: CharacterCard to chat with
        character_path: Path to character PNG file
        chat_file_path: Path to the JSONL chat file
        metadata: Optional ChatMetadata (created if None)
        messages: Optional list of existing messages

    Example:
        >>> await start_chat(character, char_path, Path("alice-chat.jsonl"))
    """
    app = ChatApp(character, character_path, chat_file_path, metadata, messages)
    await app.run_async()
