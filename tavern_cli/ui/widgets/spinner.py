"""
Loading spinner widget for indicating background operations.

This module provides animated spinner widgets for showing that
work is in progress.

Classes:
    LoadingSpinner: Animated spinner widget
"""

from textual.widget import Widget
from textual.reactive import reactive
from rich.text import Text
from datetime import datetime


class LoadingSpinner(Widget):
    """
    Animated loading spinner.

    Displays a rotating animation to indicate loading or processing.
    Updates automatically using a timer.

    Attributes:
        message: Optional message to display with spinner
        is_spinning: Whether the spinner is active
        frame: Current animation frame

    Example:
        >>> spinner = LoadingSpinner("Loading character...")
    """

    DEFAULT_CSS = """
    LoadingSpinner {
        width: auto;
        height: auto;
        content-align: center middle;
        padding: 1;
    }

    LoadingSpinner .spinner-text {
        color: $primary;
        text-style: bold;
    }
    """

    # Animation frames for the spinner
    FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    # Reactive attributes
    frame = reactive(0)
    is_spinning = reactive(True)

    def __init__(self, message: str = "Loading...", **kwargs):
        """
        Initialize loading spinner.

        Args:
            message: Message to display with spinner
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.message = message
        self._timer_handle = None

    def on_mount(self) -> None:
        """Start the spinner animation when mounted."""
        if self.is_spinning:
            self._timer_handle = self.set_interval(0.1, self._advance_frame)

    def on_unmount(self) -> None:
        """Stop the spinner animation when unmounted."""
        if self._timer_handle:
            self._timer_handle.stop()

    def _advance_frame(self) -> None:
        """Advance to the next animation frame."""
        self.frame = (self.frame + 1) % len(self.FRAMES)

    def render(self) -> Text:
        """
        Render the spinner.

        Returns:
            Rich Text with animated spinner and message
        """
        text = Text()

        if self.is_spinning:
            # Show current animation frame
            text.append(self.FRAMES[self.frame], style="bold cyan")
            text.append(" ", style="")

        text.append(self.message, style="bold")

        return text

    def start(self) -> None:
        """Start or resume spinning."""
        if not self.is_spinning:
            self.is_spinning = True
            self._timer_handle = self.set_interval(0.1, self._advance_frame)

    def stop(self) -> None:
        """Stop spinning."""
        self.is_spinning = False
        if self._timer_handle:
            self._timer_handle.stop()
            self._timer_handle = None

    def set_message(self, message: str) -> None:
        """
        Update the spinner message.

        Args:
            message: New message to display
        """
        self.message = message
        self.refresh()


class PulseSpinner(Widget):
    """
    Pulsing dot spinner (simpler alternative).

    Displays a pulsing dot animation.

    Example:
        >>> spinner = PulseSpinner("Generating response...")
    """

    DEFAULT_CSS = """
    PulseSpinner {
        width: auto;
        height: auto;
        content-align: center middle;
        padding: 1;
    }
    """

    # Pulse frames
    FRAMES = ["●", "◐", "○", "◑"]

    frame = reactive(0)

    def __init__(self, message: str = "Loading...", **kwargs):
        """
        Initialize pulse spinner.

        Args:
            message: Message to display
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.message = message

    def on_mount(self) -> None:
        """Start animation."""
        self.set_interval(0.2, self._advance_frame)

    def _advance_frame(self) -> None:
        """Advance animation frame."""
        self.frame = (self.frame + 1) % len(self.FRAMES)

    def render(self) -> Text:
        """Render the pulse spinner."""
        text = Text()
        text.append(self.FRAMES[self.frame], style="bold cyan")
        text.append(" ", style="")
        text.append(self.message, style="bold")
        return text

    def set_message(self, message: str) -> None:
        """Update message."""
        self.message = message
        self.refresh()
