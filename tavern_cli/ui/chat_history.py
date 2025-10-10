"""
Chat history browser screen.

Allows users to view, switch between, and manage chat sessions for a character.

Classes:
    ChatHistoryScreen: Modal screen for browsing chat history
"""

from pathlib import Path
from datetime import datetime
from textual.screen import ModalScreen
from textual.containers import Container, Vertical, Horizontal, ScrollableContainer
from textual.widgets import Static, Button, Label
from textual.binding import Binding
from textual.app import ComposeResult
from tavern_cli.storage import chats
from tavern_cli.models.message import ChatMetadata


class ChatHistoryItem(Static):
    """
    Widget displaying a single chat session.

    Shows chat metadata in a selectable card format.
    """

    def __init__(
        self,
        chat_id: str,
        metadata: ChatMetadata,
        message_count: int,
        file_path: Path,
        is_current: bool = False,
        **kwargs
    ):
        """
        Initialize chat history item.

        Args:
            chat_id: Chat identifier (filename without extension)
            metadata: Chat metadata
            message_count: Number of messages in chat
            file_path: Full path to chat file
            is_current: Whether this is the currently loaded chat
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.chat_id = chat_id
        self.metadata = metadata
        self.message_count = message_count
        self.file_path = file_path
        self.is_current = is_current

    def render(self) -> str:
        """Render the chat history item."""
        # Parse timestamp from chat_id (format: name-YYYY-MM-DD@HHhMMmSSs)
        try:
            date_part = self.chat_id.split('-', 1)[1]  # Get everything after first dash
            date_str = date_part.replace('@', ' ').replace('h', ':').replace('m', ':').replace('s', '')
            dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
            formatted_date = dt.strftime('%b %d, %Y at %I:%M %p')
        except (ValueError, IndexError):
            formatted_date = self.chat_id

        # Build display
        current_marker = " ◀ CURRENT" if self.is_current else ""

        lines = [
            f"[bold cyan]{formatted_date}[/bold cyan]{current_marker}",
            f"Messages: {self.message_count}",
        ]

        return "\n".join(lines)


class ChatHistoryScreen(ModalScreen):
    """
    Chat history browser screen.

    Displays all chat sessions for the current character and allows:
    - Switching between chats
    - Deleting old chats
    - Viewing chat metadata

    Attributes:
        character_name: Name of current character
        current_chat_id: ID of currently loaded chat
        data_directory: Path to data directory
        on_switch_callback: Callback when switching chats
    """

    CSS = """
    ChatHistoryScreen {
        align: center middle;
    }

    #history-container {
        width: 80;
        height: 30;
        border: thick $primary;
        background: $surface;
        padding: 1;
    }

    .history-title {
        text-align: center;
        width: 100%;
        background: $primary;
        color: $text;
        padding: 1;
        text-style: bold;
    }

    #chat-list {
        height: 1fr;
        border: solid $border;
        margin: 1 0;
    }

    ChatHistoryItem {
        padding: 1 2;
        margin: 0 1;
        border: solid $border;
        background: $panel;
    }

    ChatHistoryItem:hover {
        background: $primary-lighten-1;
        border: solid $primary;
    }

    ChatHistoryItem.-current {
        border: double $success;
        background: $success-darken-2;
    }

    #button-bar {
        height: auto;
        align: center middle;
        padding: 1;
    }

    #button-bar Button {
        margin: 0 1;
    }

    .empty-message {
        text-align: center;
        color: $text-muted;
        padding: 4;
    }
    """

    BINDINGS = [
        Binding("escape", "close", "Close", show=True),
        Binding("enter", "switch_chat", "Switch", show=True),
        Binding("delete", "delete_chat", "Delete", show=True),
    ]

    def __init__(
        self,
        character_name: str,
        current_chat_id: str,
        data_directory: Path,
        on_switch_callback=None,
        **kwargs
    ):
        """
        Initialize chat history screen.

        Args:
            character_name: Name of the character
            current_chat_id: ID of currently loaded chat
            data_directory: Path to data directory
            on_switch_callback: Function to call when switching chats
            **kwargs: Additional screen arguments
        """
        super().__init__(**kwargs)
        self.character_name = character_name
        self.current_chat_id = current_chat_id
        self.data_directory = data_directory
        self.on_switch_callback = on_switch_callback
        self.chat_items: list[ChatHistoryItem] = []
        self.selected_index: int = 0

    def compose(self) -> ComposeResult:
        """Compose the chat history screen."""
        with Container(id="history-container"):
            yield Static(
                f"Chat History - {self.character_name}",
                classes="history-title"
            )

            with ScrollableContainer(id="chat-list"):
                yield from self._build_chat_list()

            with Horizontal(id="button-bar"):
                yield Button("Switch (Enter)", id="switch-btn", variant="primary")
                yield Button("Delete (Del)", id="delete-btn", variant="error")
                yield Button("Close (Esc)", id="close-btn")

    def _build_chat_list(self):
        """Build the list of chat items."""
        # Get all chats for this character
        chat_ids = chats.list_chats(self.character_name, self.data_directory)

        if not chat_ids:
            yield Static("No chat history found.", classes="empty-message")
            return

        # Load metadata for each chat
        for chat_id in chat_ids:
            try:
                file_path = chats.get_chat_path(
                    self.character_name,
                    chat_id,
                    self.data_directory
                )

                # Load just the metadata (first line)
                import asyncio
                metadata, messages = asyncio.run(chats.load_chat(file_path))
                message_count = len(messages)

                is_current = (chat_id == self.current_chat_id)

                item = ChatHistoryItem(
                    chat_id=chat_id,
                    metadata=metadata,
                    message_count=message_count,
                    file_path=file_path,
                    is_current=is_current,
                    classes="-current" if is_current else ""
                )

                self.chat_items.append(item)
                yield item

            except Exception as e:
                # Skip chats that fail to load
                self.app.notify(f"Failed to load chat {chat_id}: {e}", severity="warning")
                continue

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "switch-btn":
            await self.action_switch_chat()
        elif event.button.id == "delete-btn":
            await self.action_delete_chat()
        elif event.button.id == "close-btn":
            self.action_close()

    async def on_chat_history_item_click(self, event) -> None:
        """Handle clicking on a chat item."""
        # Find which item was clicked
        for i, item in enumerate(self.chat_items):
            if item == event.sender:
                self.selected_index = i
                await self.action_switch_chat()
                break

    async def action_switch_chat(self) -> None:
        """Switch to the selected chat."""
        if not self.chat_items:
            return

        selected_item = self.chat_items[self.selected_index]

        # Don't switch if already current
        if selected_item.is_current:
            self.app.notify("Already viewing this chat", severity="information")
            return

        # Call the switch callback
        if self.on_switch_callback:
            await self.on_switch_callback(selected_item.chat_id, selected_item.file_path)

        self.dismiss(selected_item.chat_id)

    async def action_delete_chat(self) -> None:
        """Delete the selected chat."""
        if not self.chat_items:
            return

        selected_item = self.chat_items[self.selected_index]

        # Can't delete current chat
        if selected_item.is_current:
            self.app.notify("Cannot delete the currently active chat", severity="error")
            return

        # Confirm deletion
        # TODO: Add confirmation dialog

        try:
            # Delete the file
            selected_item.file_path.unlink()
            self.app.notify(f"Deleted chat from {selected_item.chat_id}", severity="information")

            # Refresh the list
            self.refresh()

        except Exception as e:
            self.app.notify(f"Failed to delete chat: {e}", severity="error")

    def action_close(self) -> None:
        """Close the screen."""
        self.dismiss(None)
