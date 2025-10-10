"""
Message search screen.

Allows users to search through chat messages and jump to results.

Classes:
    SearchScreen: Modal screen for searching messages
"""

from textual.screen import ModalScreen
from textual.containers import Container, Vertical, Horizontal, ScrollableContainer
from textual.widgets import Static, Input, Label
from textual.binding import Binding
from textual.app import ComposeResult
from tavern_cli.models.message import Message
import re


class SearchResultItem(Static):
    """
    Widget displaying a single search result.

    Shows message preview with highlighted matches.
    """

    def __init__(
        self,
        message: Message,
        message_index: int,
        match_text: str,
        **kwargs
    ):
        """
        Initialize search result item.

        Args:
            message: The message that matched
            message_index: Index in messages list
            match_text: Text that matched the search
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.message = message
        self.message_index = message_index
        self.match_text = match_text

    def render(self) -> str:
        """Render the search result."""
        sender = self.message.name
        text = self.message.get_active_swipe()

        # Truncate long messages
        max_length = 100
        if len(text) > max_length:
            # Try to show the match in context
            if self.match_text.lower() in text.lower():
                match_pos = text.lower().index(self.match_text.lower())
                start = max(0, match_pos - 30)
                end = min(len(text), match_pos + 70)
                text = "..." + text[start:end] + "..."
            else:
                text = text[:max_length] + "..."

        return f"[bold cyan]{sender}[/bold cyan]: {text}"


class SearchScreen(ModalScreen):
    """
    Message search screen.

    Provides real-time search through chat messages with:
    - Live search as you type
    - Case-insensitive matching
    - Regex support (if query starts with /)
    - Jump to selected message

    Attributes:
        messages: List of messages to search
        on_select_callback: Callback when message is selected
    """

    CSS = """
    SearchScreen {
        align: center middle;
    }

    #search-container {
        width: 80;
        height: 30;
        border: thick $primary;
        background: $surface;
        padding: 1;
    }

    .search-title {
        text-align: center;
        width: 100%;
        background: $primary;
        color: $text;
        padding: 1;
        text-style: bold;
    }

    #search-input-container {
        height: auto;
        padding: 1 0;
    }

    #search-input {
        width: 100%;
    }

    #search-results {
        height: 1fr;
        border: solid $border;
        margin: 1 0;
    }

    SearchResultItem {
        padding: 1 2;
        margin: 0 1;
        border: solid $border;
        background: $panel;
    }

    SearchResultItem:hover {
        background: $primary-lighten-1;
        border: solid $primary;
    }

    .search-stats {
        text-align: center;
        color: $text-muted;
        padding: 1;
    }

    .no-results {
        text-align: center;
        color: $text-muted;
        padding: 4;
    }
    """

    BINDINGS = [
        Binding("escape", "close", "Close", show=True),
        Binding("enter", "select", "Jump", show=True),
        Binding("ctrl+f", "focus_search", "Focus Search", show=False),
    ]

    def __init__(
        self,
        messages: list[Message],
        on_select_callback=None,
        **kwargs
    ):
        """
        Initialize search screen.

        Args:
            messages: List of messages to search through
            on_select_callback: Function to call when message selected
            **kwargs: Additional screen arguments
        """
        super().__init__(**kwargs)
        self.messages = messages
        self.on_select_callback = on_select_callback
        self.search_results: list[tuple[int, Message, str]] = []
        self.selected_index: int = 0

    def compose(self) -> ComposeResult:
        """Compose the search screen."""
        with Container(id="search-container"):
            yield Static(
                "Search Messages (Ctrl+F)",
                classes="search-title"
            )

            with Container(id="search-input-container"):
                yield Input(
                    placeholder="Type to search... (use /regex/ for regex)",
                    id="search-input"
                )

            yield Label("", id="search-stats", classes="search-stats")

            with ScrollableContainer(id="search-results"):
                yield Static("Type to search...", classes="no-results")

    def on_mount(self) -> None:
        """Focus search input when mounted."""
        search_input = self.query_one("#search-input", Input)
        search_input.focus()

    async def on_input_changed(self, event: Input.Changed) -> None:
        """Handle search input changes."""
        if event.input.id != "search-input":
            return

        query = event.value.strip()

        if not query:
            # Clear results
            self.search_results = []
            self._update_results_display()
            return

        # Perform search
        self._perform_search(query)
        self._update_results_display()

    def _perform_search(self, query: str) -> None:
        """
        Search messages for query.

        Args:
            query: Search query (supports regex if starts with /)
        """
        self.search_results = []

        # Check if regex mode
        is_regex = query.startswith('/') and query.endswith('/') and len(query) > 2

        if is_regex:
            # Extract regex pattern
            pattern_str = query[1:-1]
            try:
                pattern = re.compile(pattern_str, re.IGNORECASE)
            except re.error:
                # Invalid regex
                return
        else:
            # Simple case-insensitive search
            query_lower = query.lower()

        # Search through all messages
        for i, message in enumerate(self.messages):
            text = message.get_active_swipe()

            if is_regex:
                match = pattern.search(text)
                if match:
                    self.search_results.append((i, message, match.group(0)))
            else:
                if query_lower in text.lower():
                    # Find the actual matched text for highlighting
                    match_start = text.lower().index(query_lower)
                    match_text = text[match_start:match_start + len(query)]
                    self.search_results.append((i, message, match_text))

    def _update_results_display(self) -> None:
        """Update the results display."""
        results_container = self.query_one("#search-results", ScrollableContainer)
        stats_label = self.query_one("#search-stats", Label)

        # Clear existing results
        results_container.remove_children()

        if not self.search_results:
            results_container.mount(
                Static("No results found.", classes="no-results")
            )
            stats_label.update("")
            return

        # Update stats
        stats_label.update(f"Found {len(self.search_results)} result(s)")

        # Add result items
        for i, (msg_idx, message, match_text) in enumerate(self.search_results):
            item = SearchResultItem(
                message=message,
                message_index=msg_idx,
                match_text=match_text,
                classes="-selected" if i == self.selected_index else ""
            )
            results_container.mount(item)

    async def on_search_result_item_click(self, event) -> None:
        """Handle clicking on a search result."""
        # Find which item was clicked
        for i, (msg_idx, _, _) in enumerate(self.search_results):
            item = event.sender
            if hasattr(item, 'message_index'):
                self.selected_index = i
                await self.action_select()
                break

    async def action_select(self) -> None:
        """Select the current result and jump to message."""
        if not self.search_results:
            return

        msg_idx, message, _ = self.search_results[self.selected_index]

        # Call the selection callback
        if self.on_select_callback:
            await self.on_select_callback(msg_idx)

        self.dismiss(msg_idx)

    def action_focus_search(self) -> None:
        """Focus the search input."""
        search_input = self.query_one("#search-input", Input)
        search_input.focus()

    def action_close(self) -> None:
        """Close the search screen."""
        self.dismiss(None)
