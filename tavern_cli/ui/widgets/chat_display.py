"""
Chat display widgets for message rendering and swipe navigation.

This module provides widgets for displaying chat messages with support for
swipes (alternative responses), including visual indicators and keyboard hints.

Classes:
    MessageWidget: Widget for displaying a single message
    ChatDisplay: Scrollable container for all chat messages
"""

from textual.widgets import Static
from textual.containers import VerticalScroll
from textual.app import ComposeResult
from rich.text import Text
from rich.panel import Panel
from tavern_cli.models.message import Message


class MessageWidget(Static):
    """
    Widget for displaying a single chat message.

    Shows the message text with sender name, and displays swipe indicators
    and keyboard hints when applicable. User messages and AI messages are
    styled differently.

    Attributes:
        message: The Message instance to display
        is_last: Whether this is the last message in the chat
        show_hints: Whether to show keyboard navigation hints

    Example:
        >>> msg = Message.create_user_message("You", "Hello!")
        >>> widget = MessageWidget(msg)
    """

    def __init__(
        self,
        message: Message,
        is_last: bool = False,
        show_hints: bool = False,
        **kwargs
    ):
        """
        Initialize the message widget.

        Args:
            message: The Message instance to display
            is_last: Whether this is the last message (for hints)
            show_hints: Whether to show keyboard navigation hints
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.message = message
        self.is_last = is_last
        self.show_hints = show_hints

    def render(self) -> Panel:
        """
        Render the message as a Rich Panel.

        Returns:
            Rich Panel with formatted message content

        Example:
            >>> widget.render()
            Panel(...)
        """
        # Get the active swipe text
        text_content = self.message.get_active_swipe()

        # Build the display text
        display_text = Text()

        # Add message content
        display_text.append(text_content)

        # Add swipe indicator if multiple swipes exist
        swipe_count = self.message.get_swipe_count()
        if swipe_count > 1:
            display_text.append("\n\n")
            swipe_num = self.message.swipe_id + 1  # 1-indexed for display
            swipe_indicator = f"[Swipe {swipe_num}/{swipe_count}]"
            display_text.append(swipe_indicator, style="dim italic")

        # Add keyboard hints for last AI message
        if self.is_last and not self.message.is_user and self.show_hints:
            display_text.append("\n")
            hints = "← → cycle | Ctrl+N new"
            display_text.append(hints, style="dim")

        # Style based on sender
        if self.message.is_user:
            # User message - lighter style
            title = f"[bold cyan]{self.message.name}[/bold cyan]"
            border_style = "cyan"
        else:
            # AI message - highlighted style
            title = f"[bold green]{self.message.name}[/bold green]"
            border_style = "green"

        # Create panel with styled border
        panel = Panel(
            display_text,
            title=title,
            border_style=border_style,
            padding=(0, 1)
        )

        return panel

    def update_message(self, message: Message, is_last: bool = False) -> None:
        """
        Update the displayed message and refresh.

        Args:
            message: New message to display
            is_last: Whether this is now the last message

        Example:
            >>> widget.update_message(new_msg, is_last=True)
        """
        self.message = message
        self.is_last = is_last
        self.refresh()


class ChatDisplay(VerticalScroll):
    """
    Scrollable container for displaying all chat messages.

    Manages a list of MessageWidget instances and provides methods for
    adding messages, updating the display, and scrolling to bottom.

    Attributes:
        messages: List of Message instances being displayed

    Example:
        >>> display = ChatDisplay()
        >>> display.add_message(msg)
        >>> display.scroll_to_bottom()
    """

    def __init__(self, **kwargs):
        """
        Initialize the chat display container.

        Args:
            **kwargs: Additional container arguments
        """
        super().__init__(**kwargs)
        self.messages: list[Message] = []

    def add_message(self, message: Message) -> None:
        """
        Add a new message to the display.

        Creates a MessageWidget and adds it to the container, then
        scrolls to show the new message.

        Args:
            message: Message to add to the display

        Example:
            >>> display.add_message(user_msg)
        """
        self.messages.append(message)
        self.refresh_display()

    def update_last_message(self, message: Message) -> None:
        """
        Update the last message in the display.

        Used when a message is modified (e.g., swipe changed, new swipe added).

        Args:
            message: Updated message to display

        Example:
            >>> display.update_last_message(msg)
        """
        if self.messages:
            self.messages[-1] = message
            self.refresh_display()

    def refresh_display(self) -> None:
        """
        Refresh the entire chat display.

        Clears all widgets and recreates them from the messages list.
        This is called when messages are added or modified.

        Example:
            >>> display.refresh_display()
        """
        # Remove all existing message widgets
        self.remove_children()

        # Recreate widgets for all messages
        for i, msg in enumerate(self.messages):
            is_last = (i == len(self.messages) - 1)
            # Only show hints on last AI message
            show_hints = is_last and not msg.is_user

            widget = MessageWidget(
                msg,
                is_last=is_last,
                show_hints=show_hints
            )
            self.mount(widget)

        # Scroll to bottom to show latest message
        self.scroll_end(animate=False)

    def scroll_to_bottom(self) -> None:
        """
        Scroll the display to show the latest message.

        Example:
            >>> display.scroll_to_bottom()
        """
        self.scroll_end(animate=True)

    def get_last_message(self) -> Message | None:
        """
        Get the last message in the chat.

        Returns:
            Last Message instance, or None if no messages

        Example:
            >>> last_msg = display.get_last_message()
        """
        return self.messages[-1] if self.messages else None

    def remove_children(self) -> None:
        """
        Remove all child widgets from the container.

        Helper method for clearing the display before refresh.
        """
        for child in list(self.children):
            child.remove()
