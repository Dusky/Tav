"""
Character selection launcher with new/continue chat options.

Integrates CharacterSelectScreen with chat launching functionality.
"""

from pathlib import Path
from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Static, Button
from textual.binding import Binding
from tavern_cli.ui.character_select import CharacterSelectScreen
from tavern_cli.ui.app import start_chat
from tavern_cli.storage import chats, config
from tavern_cli.models.character import CharacterCard
from tavern_cli.storage.config import AppSettings


class CharacterLauncherApp(App):
    """
    Wrapper app for character selection with chat options.

    Shows character selector and handles launching chats.
    """

    BINDINGS = [
        Binding("escape", "quit", "Quit", show=True),
        Binding("n", "new_chat", "New Chat", show=True),
        Binding("c", "continue_chat", "Continue", show=True),
    ]

    CSS = """
    CharacterLauncherApp {
        background: $surface;
    }

    .instructions {
        dock: bottom;
        height: 3;
        background: $panel;
        content-align: center middle;
        color: $text-muted;
    }
    """

    def __init__(self, data_dir: Path, settings: AppSettings, force_new: bool = False):
        """
        Initialize launcher.

        Args:
            data_dir: Path to data directory
            settings: App settings
            force_new: If True, always start new chat
        """
        super().__init__()
        self.data_dir = data_dir
        self.settings = settings
        self.force_new = force_new
        self.selected_character: CharacterCard | None = None
        self.selected_char_path: Path | None = None
        self.chat_info: tuple | None = None

    def compose(self) -> ComposeResult:
        """Compose the launcher."""
        yield Static(
            "↑↓ Navigate  •  Enter/C Continue  •  N New Chat  •  Esc Quit",
            classes="instructions"
        )

    async def on_mount(self) -> None:
        """Show character selector when mounted."""
        await self._show_character_selector()

    async def _show_character_selector(self) -> None:
        """Show the character selection screen."""
        def handle_selection(character: CharacterCard | None) -> None:
            """Callback for character selection."""
            if character:
                # Find the character path
                from tavern_cli.storage import characters
                char_path = characters.get_character_path(
                    character.data.name.lower(),
                    self.data_dir
                )
                self.selected_character = character
                self.selected_char_path = char_path

                # Launch chat
                if self.force_new:
                    self.action_new_chat()
                else:
                    self.action_continue_chat()

        screen = CharacterSelectScreen(self.data_dir)
        result = await self.push_screen(screen)

        if result:
            handle_selection(result)
        else:
            # User cancelled
            self.exit()

    def action_new_chat(self) -> None:
        """Start a new chat with selected character."""
        if not self.selected_character or not self.selected_char_path:
            return

        # Create new chat ID
        new_chat_id = chats.generate_chat_id(self.selected_character.data.name)
        chat_file_path = chats.get_chat_path(
            self.selected_character.data.name,
            new_chat_id,
            self.data_dir
        )

        # Store chat info for exit handler
        self.chat_info = (
            self.selected_character,
            self.selected_char_path,
            chat_file_path,
            None,
            []
        )

        # Exit launcher
        self.exit()

    def action_continue_chat(self) -> None:
        """Continue the latest chat with selected character."""
        if not self.selected_character or not self.selected_char_path:
            return

        # Get latest chat or create new one
        latest_chat = chats.get_latest_chat_path(
            self.selected_character.data.name,
            self.data_dir
        )

        if latest_chat:
            # Load existing chat
            import asyncio
            metadata, messages = asyncio.run(chats.load_chat(latest_chat))
            chat_file_path = latest_chat
        else:
            # No existing chats, create new one
            new_chat_id = chats.generate_chat_id(self.selected_character.data.name)
            chat_file_path = chats.get_chat_path(
                self.selected_character.data.name,
                new_chat_id,
                self.data_dir
            )
            metadata = None
            messages = []

        # Store chat info for exit handler
        self.chat_info = (
            self.selected_character,
            self.selected_char_path,
            chat_file_path,
            metadata,
            messages
        )

        # Exit launcher
        self.exit()


async def launch_character_selector(
    data_dir: Path,
    settings: AppSettings,
    force_new: bool = False
) -> None:
    """
    Launch the character selector.

    Args:
        data_dir: Path to data directory
        settings: App settings
        force_new: If True, always start new chat
    """
    app = CharacterLauncherApp(data_dir, settings, force_new)
    await app.run_async()

    # After app exits, check if we should launch chat
    if app.chat_info:
        character, char_path, chat_file_path, metadata, messages = app.chat_info
        await start_chat(character, char_path, chat_file_path, metadata, messages)
