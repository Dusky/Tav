"""
Enhanced status bar widget with real-time token tracking.

This module provides a StatusBar widget that displays:
- Provider and model information
- Token usage with color-coded warnings
- Lorebook activity
- Swipe information
- Current time

The status bar updates in real-time and provides visual feedback
about context window usage.
"""

from datetime import datetime
from textual.widget import Widget
from textual.reactive import reactive
from rich.text import Text


class StatusBar(Widget):
    """
    Status bar showing provider, tokens, and other chat information.

    The status bar is sticky at the top of the screen and updates
    in real-time as the conversation progresses.

    Attributes:
        provider_name: Current AI provider name
        model_name: Current model name
        tokens_used: Number of tokens currently in context
        tokens_max: Maximum tokens for the model
        lorebook_count: Number of active lorebook entries
        swipe_current: Current swipe number (1-indexed)
        swipe_total: Total number of swipes
        show_time: Whether to show current time

    Token Usage Colors:
        - Green: < 50% of max context
        - Yellow: 50-80% of max context
        - Red: > 80% of max context
    """

    DEFAULT_CSS = """
    StatusBar {
        height: 1;
        background: $panel;
        color: $text;
        padding: 0 1;
        dock: top;
    }
    """

    # Reactive attributes that trigger updates
    provider_name = reactive("OpenAI")
    model_name = reactive("gpt-4")
    tokens_used = reactive(0)
    tokens_max = reactive(8192)
    lorebook_count = reactive(0)
    swipe_current = reactive(0)
    swipe_total = reactive(0)
    show_time = reactive(True)
    is_generating = reactive(False)

    def __init__(
        self,
        provider: str = "OpenAI",
        model: str = "gpt-4",
        tokens_max: int = 8192,
        show_time: bool = True
    ):
        """
        Initialize status bar.

        Args:
            provider: Provider name to display
            model: Model name to display
            tokens_max: Maximum tokens for the model
            show_time: Whether to show current time
        """
        super().__init__()
        self.provider_name = provider
        self.model_name = model
        self.tokens_max = tokens_max
        self.show_time = show_time

    def render(self) -> Text:
        """
        Render the status bar content.

        Returns:
            Rich Text object with formatted status bar
        """
        parts = []

        # Provider and model with icon
        if self.is_generating:
            parts.append(Text("◆ ", style="bold cyan blink"))
            parts.append(Text(f"{self.provider_name}: ", style="bold cyan"))
            parts.append(Text(f"{self.model_name} ", style="cyan"))
            parts.append(Text("[GENERATING...]", style="bold green blink"))
        else:
            parts.append(Text("◆ ", style="bold cyan"))
            parts.append(Text(f"{self.provider_name}: ", style="bold cyan"))
            parts.append(Text(f"{self.model_name}", style="cyan"))

        # Separator
        parts.append(Text(" │ ", style="dim"))

        # Tokens with color coding and icon
        token_text, token_style = self._format_tokens()
        parts.append(token_text)

        # Lorebook info (if active)
        if self.lorebook_count > 0:
            parts.append(Text(" │ ", style="dim"))
            parts.append(Text("◈ ", style="green"))
            parts.append(Text(f"World: {self.lorebook_count}", style="green"))

        # Swipe info (if multiple swipes)
        if self.swipe_total > 1:
            parts.append(Text(" │ ", style="dim"))
            parts.append(Text("⟳ ", style="magenta"))
            parts.append(Text(f"{self.swipe_current}/{self.swipe_total}", style="magenta"))

        # Time (if enabled)
        if self.show_time:
            current_time = datetime.now().strftime("%H:%M")
            parts.append(Text(" │ ", style="dim"))
            parts.append(Text("⏰ ", style="dim"))
            parts.append(Text(current_time, style="dim"))

        # Combine all parts
        result = Text()
        for part in parts:
            result.append(part)

        return result

    def _format_tokens(self) -> tuple[Text, str]:
        """
        Format token usage with appropriate color coding.

        Returns:
            Tuple of (Text object, style name)
        """
        # Calculate percentage
        if self.tokens_max > 0:
            percentage = (self.tokens_used / self.tokens_max) * 100
        else:
            percentage = 0

        # Determine color and icon based on usage
        if percentage < 50:
            style = "green"
            icon = "●"
        elif percentage < 80:
            style = "yellow"
            icon = "◐"
        else:
            style = "red bold"
            icon = "◉"

        # Format text
        text = Text()
        text.append(f"{icon} ", style=style)
        text.append("Tokens: ", style="bold")
        text.append(f"{self.tokens_used:,}", style=style)
        text.append("/", style="dim")
        text.append(f"{self.tokens_max:,}", style="dim")
        text.append(f" ({percentage:.0f}%)", style=style)

        return text, style

    def update_provider(self, provider: str, model: str, tokens_max: int) -> None:
        """
        Update provider information.

        Args:
            provider: New provider name
            model: New model name
            tokens_max: New token maximum
        """
        self.provider_name = provider
        self.model_name = model
        self.tokens_max = tokens_max

    def update_tokens(self, used: int) -> None:
        """
        Update token usage.

        Args:
            used: Number of tokens currently used
        """
        self.tokens_used = used

    def update_lorebook(self, count: int) -> None:
        """
        Update lorebook entry count.

        Args:
            count: Number of active lorebook entries
        """
        self.lorebook_count = count

    def update_swipe_info(self, current: int, total: int) -> None:
        """
        Update swipe information.

        Args:
            current: Current swipe number (1-indexed)
            total: Total number of swipes
        """
        self.swipe_current = current
        self.swipe_total = total

    def get_token_usage_percentage(self) -> float:
        """
        Get current token usage as percentage.

        Returns:
            Percentage of context window used (0-100)
        """
        if self.tokens_max > 0:
            return (self.tokens_used / self.tokens_max) * 100
        return 0.0

    def is_token_warning(self) -> bool:
        """
        Check if token usage is in warning range (>80%).

        Returns:
            True if tokens are > 80% of max
        """
        return self.get_token_usage_percentage() > 80

    def set_generating(self, generating: bool) -> None:
        """
        Set generation status.

        Args:
            generating: True if AI is currently generating
        """
        self.is_generating = generating
