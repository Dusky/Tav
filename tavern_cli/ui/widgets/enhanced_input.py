"""
Enhanced input widget with multi-line support and history.

This module provides an improved input widget for the chat interface with:
- Multi-line input (Shift+Enter for newlines)
- Input history navigation (Up/Down arrows)
- Line/word/character counting
- Auto-saving drafts

Classes:
    EnhancedInput: TextArea-based input with history and stats
"""

from textual.widgets import TextArea
from textual.message import Message
from textual import events


class EnhancedInput(TextArea):
    """
    Enhanced input widget with multi-line support and history.

    Provides improved text input with:
    - Multi-line editing (Shift+Enter adds newlines, Enter submits)
    - Input history (Up/Down arrows cycle through previous messages)
    - Visual feedback (line/word/char count)
    - Draft auto-save

    Attributes:
        history: List of previous input messages
        history_index: Current position in history (-1 = not browsing)
        current_draft: Temporary storage for current text when browsing history

    Example:
        >>> input_widget = EnhancedInput(id="message-input")
        >>> input_widget.focus()
    """

    class Submitted(Message):
        """Message sent when user submits input (presses Enter without Shift)."""

        def __init__(self, value: str) -> None:
            """
            Initialize submission message.

            Args:
                value: The text content being submitted
            """
            super().__init__()
            self.value = value

    def __init__(self, **kwargs) -> None:
        """
        Initialize the enhanced input widget.

        Args:
            **kwargs: Additional TextArea arguments
        """
        # Remove language parameter if present (we don't want syntax highlighting)
        kwargs.pop("language", None)

        super().__init__(**kwargs)

        # Input history (use different name to avoid conflict with TextArea.history)
        self.input_history: list[str] = []
        self.history_index: int = -1
        self.current_draft: str = ""

        # Set single line by default (user can expand with Shift+Enter)
        self.show_line_numbers = False

    def on_mount(self) -> None:
        """Configure widget when mounted."""
        # Set placeholder text
        if not self.text:
            self.load_text("Type your message... (Shift+Enter for newlines, Enter to send)")

    async def on_key(self, event: events.Key) -> None:
        """
        Handle key presses.

        Args:
            event: Key event
        """
        # Enter without Shift = Submit
        if event.key == "enter" and not event.shift:
            event.prevent_default()
            event.stop()
            await self._submit()

        # Up arrow = Previous in history
        elif event.key == "up":
            # Only navigate history if cursor is on first line
            if self.cursor_location[0] == 0:
                event.prevent_default()
                event.stop()
                self._history_previous()

        # Down arrow = Next in history
        elif event.key == "down":
            # Only navigate history if cursor is on last line
            line_count = len(self.text.split("\n"))
            if self.cursor_location[0] >= line_count - 1:
                event.prevent_default()
                event.stop()
                self._history_next()

    async def _submit(self) -> None:
        """Submit the current input."""
        text = self.text.strip()

        # Ignore empty submissions
        if not text:
            return

        # Add to history (don't add duplicates of last message)
        if not self.input_history or self.input_history[-1] != text:
            self.input_history.append(text)

        # Reset history navigation
        self.history_index = -1
        self.current_draft = ""

        # Post submission message
        self.post_message(self.Submitted(text))

        # Clear input
        self.clear()

    def _history_previous(self) -> None:
        """Navigate to previous message in history."""
        if not self.input_history:
            return

        # First time browsing history - save current draft
        if self.history_index == -1:
            self.current_draft = self.text
            self.history_index = len(self.input_history)

        # Move to previous item
        if self.history_index > 0:
            self.history_index -= 1
            self.load_text(self.input_history[self.history_index])

    def _history_next(self) -> None:
        """Navigate to next message in history."""
        if self.history_index == -1:
            return  # Not browsing history

        # Move to next item
        self.history_index += 1

        # Back to current draft
        if self.history_index >= len(self.input_history):
            self.history_index = -1
            self.load_text(self.current_draft)
        else:
            self.load_text(self.input_history[self.history_index])

    def get_stats(self) -> dict[str, int]:
        """
        Get text statistics.

        Returns:
            Dict with line_count, word_count, char_count
        """
        text = self.text
        lines = text.split("\n") if text else []
        words = text.split() if text else []

        return {
            "line_count": len(lines),
            "word_count": len(words),
            "char_count": len(text)
        }
