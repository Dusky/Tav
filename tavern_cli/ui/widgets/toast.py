"""
Toast notification widget for temporary messages.

This module provides a toast notification system for displaying
brief, auto-dismissing messages to the user.

Classes:
    Toast: Individual toast notification widget
    ToastContainer: Container for managing multiple toasts
"""

from textual.widget import Widget
from textual.widgets import Static
from textual.containers import VerticalScroll
from rich.text import Text
from asyncio import create_task, sleep


class Toast(Static):
    """
    Individual toast notification.

    A toast is a temporary message that appears on screen and
    auto-dismisses after a duration.

    Attributes:
        message: The message text to display
        toast_type: Type of toast (success, warning, error, info)
        duration: How long to show the toast in seconds

    Example:
        >>> toast = Toast("Settings saved!", "success")
    """

    DEFAULT_CSS = """
    Toast {
        width: 50;
        height: auto;
        padding: 1 2;
        margin: 1;
        border: solid $border;
        background: $surface;
    }

    Toast.toast-success {
        background: $success;
        color: $background;
        border: solid $success;
    }

    Toast.toast-warning {
        background: $warning;
        color: $background;
        border: solid $warning;
    }

    Toast.toast-error {
        background: $error;
        color: $background;
        border: solid $error;
    }

    Toast.toast-info {
        background: $info;
        color: $background;
        border: solid $info;
    }
    """

    def __init__(
        self,
        message: str,
        toast_type: str = "info",
        duration: float = 3.0,
        **kwargs
    ):
        """
        Initialize toast notification.

        Args:
            message: Message to display
            toast_type: Type of toast (success, warning, error, info)
            duration: Seconds to show the toast
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.message = message
        self.toast_type = toast_type
        self.duration = duration
        self.add_class(f"toast-{toast_type}")

    def render(self) -> Text:
        """
        Render the toast message.

        Returns:
            Rich Text with formatted message
        """
        # Add icon based on type
        icons = {
            "success": "✓",
            "warning": "⚠",
            "error": "✗",
            "info": "ℹ"
        }
        icon = icons.get(self.toast_type, "ℹ")

        text = Text()
        text.append(f"{icon} ", style="bold")
        text.append(self.message)
        return text

    async def on_mount(self) -> None:
        """Auto-dismiss the toast after duration."""
        await sleep(self.duration)
        await self.remove()


class ToastContainer(VerticalScroll):
    """
    Container for managing toast notifications.

    Displays toasts in a vertical stack and manages their lifecycle.

    Example:
        >>> container = ToastContainer()
        >>> await container.show_toast("File saved!", "success")
    """

    DEFAULT_CSS = """
    ToastContainer {
        width: auto;
        height: auto;
        max-height: 20;
        align: right top;
        layer: overlay;
        offset-x: -2;
        offset-y: 2;
    }
    """

    async def show_toast(
        self,
        message: str,
        toast_type: str = "info",
        duration: float = 3.0
    ) -> None:
        """
        Show a new toast notification.

        Args:
            message: Message to display
            toast_type: Type of toast (success, warning, error, info)
            duration: Seconds to show the toast

        Example:
            >>> await container.show_toast("Character loaded!", "success")
        """
        toast = Toast(message, toast_type, duration)
        await self.mount(toast)
        toast.add_class("fade-in")

    async def show_success(self, message: str, duration: float = 3.0) -> None:
        """Show success toast."""
        await self.show_toast(message, "success", duration)

    async def show_warning(self, message: str, duration: float = 3.0) -> None:
        """Show warning toast."""
        await self.show_toast(message, "warning", duration)

    async def show_error(self, message: str, duration: float = 3.0) -> None:
        """Show error toast."""
        await self.show_toast(message, "error", duration)

    async def show_info(self, message: str, duration: float = 3.0) -> None:
        """Show info toast."""
        await self.show_toast(message, "info", duration)
