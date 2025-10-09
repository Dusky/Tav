"""
Multi-line text area editor with token counting.

This module provides a text editing widget for character fields,
with real-time token counting and auto-resizing.

Classes:
    TextAreaEditor: Multi-line text editor with token display
"""

from textual.widgets import TextArea, Static
from textual.containers import Vertical
from textual.app import ComposeResult
from tavern_cli.utils.tokenizers import count_tokens


class TextAreaEditor(Vertical):
    """
    Multi-line text editor with token counting.

    Combines a TextArea with a token counter label that updates
    in real-time as the user types.

    Attributes:
        label: Field label text
        initial_value: Initial text content
        max_height: Maximum height in lines (None for unlimited)
        show_tokens: Whether to show token count

    Example:
        >>> editor = TextAreaEditor(
        ...     label="Description",
        ...     initial_value="A character description...",
        ...     show_tokens=True
        ... )
    """

    DEFAULT_CSS = """
    TextAreaEditor {
        height: auto;
        margin-bottom: 1;
    }

    TextAreaEditor .editor-label {
        text-style: bold;
        color: $text;
        margin-bottom: 0;
    }

    TextAreaEditor .editor-textarea {
        height: auto;
        min-height: 3;
        border: solid $border;
    }

    TextAreaEditor .editor-textarea:focus {
        border: solid $primary;
    }

    TextAreaEditor .token-counter {
        text-align: right;
        color: $text-muted;
        text-style: italic;
        margin-top: 0;
    }
    """

    def __init__(
        self,
        label: str = "",
        initial_value: str = "",
        max_height: int | None = None,
        show_tokens: bool = True,
        **kwargs
    ):
        """
        Initialize text area editor.

        Args:
            label: Field label
            initial_value: Initial text content
            max_height: Maximum height in lines
            show_tokens: Whether to show token count
            **kwargs: Additional container arguments
        """
        super().__init__(**kwargs)
        self.label_text = label
        self.initial_value = initial_value
        self.max_height = max_height
        self.show_tokens = show_tokens
        self._token_count = 0

    def compose(self) -> ComposeResult:
        """Compose the editor widgets."""
        # Label
        if self.label_text:
            yield Static(f"{self.label_text}:", classes="editor-label")

        # Text area
        text_area = TextArea(
            self.initial_value,
            classes="editor-textarea"
        )
        if self.max_height:
            text_area.styles.max_height = self.max_height
        yield text_area

        # Token counter
        if self.show_tokens:
            self._token_count = count_tokens(self.initial_value)
            yield Static(
                f"({self._token_count:,} tokens)",
                classes="token-counter"
            )

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """
        Handle text area changes.

        Args:
            event: Change event from TextArea
        """
        self._on_text_changed(event.text_area.text)

    def _on_text_changed(self, text: str) -> None:
        """
        Handle text changes.

        Updates token count when text changes.

        Args:
            text: New text content
        """
        if not self.show_tokens:
            return

        # Count tokens
        self._token_count = count_tokens(text)

        # Update counter display
        counter = self.query_one(".token-counter", Static)
        counter.update(f"({self._token_count:,} tokens)")

    @property
    def value(self) -> str:
        """
        Get current text value.

        Returns:
            Current text content
        """
        text_area = self.query_one(TextArea)
        return text_area.text

    @value.setter
    def value(self, text: str) -> None:
        """
        Set text value.

        Args:
            text: New text content
        """
        text_area = self.query_one(TextArea)
        text_area.text = text
        self._on_text_changed(text)

    @property
    def token_count(self) -> int:
        """
        Get current token count.

        Returns:
            Number of tokens in current text
        """
        return self._token_count

    def focus(self) -> None:
        """Focus the text area."""
        text_area = self.query_one(TextArea)
        text_area.focus()
