"""
Chat display widgets for message rendering and swipe navigation.

This module provides widgets for displaying chat messages with support for
swipes (alternative responses), including visual indicators and keyboard hints.

Classes:
    MessageWidget: Widget for displaying a single message
    TypingIndicator: Animated typing indicator widget
    ChatDisplay: Scrollable container for all chat messages
"""

import re
from textual.widgets import Static
from textual.containers import VerticalScroll
from textual.app import ComposeResult
from rich.text import Text
from rich.panel import Panel
from rich.markdown import Markdown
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

    def _format_markdown(self, text: str) -> Text:
        """
        Format text with markdown-style syntax.

        Supports:
        - **bold** or __bold__
        - *italic* or _italic_
        - `code`
        - ```code blocks```
        - *action text* (asterisk actions like *smiles*)

        Args:
            text: Raw text with markdown formatting

        Returns:
            Rich Text object with formatting applied
        """
        result = Text()
        pos = 0

        # Pattern for markdown elements
        # Order matters: code blocks first, then inline code, then bold, then italic
        patterns = [
            (r'```([^`]+)```', 'code_block'),  # Code blocks
            (r'`([^`]+)`', 'code'),             # Inline code
            (r'\*\*([^*]+)\*\*', 'bold'),       # Bold **text**
            (r'__([^_]+)__', 'bold'),           # Bold __text__
            (r'\*([^*]+)\*', 'italic'),         # Italic *text* or action
            (r'(?<!\w)_([^_\n]+)_(?!\w)', 'italic'),  # Italic _text_ (not in identifiers, not spanning newlines)
        ]

        # Combined pattern
        combined_pattern = '|'.join(f'({p})' for p, _ in patterns)

        for match in re.finditer(combined_pattern, text):
            # Add text before match
            if match.start() > pos:
                result.append(text[pos:match.start()])

            # Determine which pattern matched
            matched_text = match.group(0)
            inner_text = None
            style = None

            # Code block
            if matched_text.startswith('```'):
                inner_text = match.group(1)
                if inner_text:
                    result.append(inner_text, style="bold on #2d2d2d")
            # Inline code
            elif matched_text.startswith('`'):
                inner_text = match.group(4) or match.group(5)
                if inner_text:
                    result.append(inner_text, style="bold cyan on #2d2d2d")
            # Bold
            elif matched_text.startswith('**') or matched_text.startswith('__'):
                inner_text = match.group(7) or match.group(9)
                if inner_text:
                    result.append(inner_text, style="bold")
            # Italic (could be action text if between asterisks)
            elif matched_text.startswith('*'):
                inner_text = match.group(11)
                # Check if this looks like an action (lowercase verb or description)
                if inner_text and (inner_text[0].islower() or ' ' in inner_text):
                    result.append(inner_text, style="italic magenta")
                elif inner_text:
                    result.append(inner_text, style="italic")
            elif matched_text.startswith('_'):
                inner_text = match.group(13)
                if inner_text:
                    result.append(inner_text, style="italic")

            pos = match.end()

        # Add remaining text
        if pos < len(text):
            result.append(text[pos:])

        return result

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

        # Format markdown in the message
        display_text = self._format_markdown(text_content)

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


class TypingIndicator(Static):
    """
    Animated typing indicator widget.

    Shows a cute animated "..." to indicate the AI is generating a response.
    The animation cycles through different states to create a pulsing effect.

    Example:
        >>> indicator = TypingIndicator("Alice")
        >>> indicator.show()
        >>> # ... later ...
        >>> indicator.hide()
    """

    def __init__(self, character_name: str = "AI", **kwargs):
        """
        Initialize the typing indicator.

        Args:
            character_name: Name of the AI character (for display)
            **kwargs: Additional widget arguments
        """
        super().__init__("", **kwargs)
        self.character_name = character_name
        self.animation_state = 0
        self._timer = None

    def on_mount(self) -> None:
        """Start the animation when mounted."""
        self.start_animation()

    def on_unmount(self) -> None:
        """Stop the animation when unmounted."""
        self.stop_animation()

    def start_animation(self) -> None:
        """Start the typing animation."""
        self.animation_state = 0
        self._update_display()
        # Update every 0.5 seconds
        self._timer = self.set_interval(0.5, self._animate)

    def stop_animation(self) -> None:
        """Stop the typing animation."""
        if self._timer:
            self._timer.stop()
            self._timer = None

    def _animate(self) -> None:
        """Animate the typing indicator."""
        self.animation_state = (self.animation_state + 1) % 4
        self._update_display()

    def _update_display(self) -> None:
        """Update the display based on animation state."""
        # Create different dot patterns
        dots = [
            "   ",
            ".  ",
            ".. ",
            "..."
        ]
        dot_pattern = dots[self.animation_state]

        # Create the display text
        display_text = Text()
        display_text.append(f"{self.character_name} is typing", style="dim italic")
        display_text.append(dot_pattern, style="dim italic green")

        # Update with a panel
        panel = Panel(
            display_text,
            title=f"[dim green]{self.character_name}[/dim green]",
            border_style="dim green",
            padding=(0, 1)
        )

        self.update(panel)


class ChatDisplay(VerticalScroll):
    """
    Scrollable container for displaying all chat messages.

    Manages a list of MessageWidget instances and provides methods for
    adding messages, updating the display, and scrolling to bottom.

    Attributes:
        messages: List of Message instances being displayed
        show_separators: Whether to show separators between messages

    Example:
        >>> display = ChatDisplay()
        >>> display.add_message(msg)
        >>> display.scroll_to_bottom()
    """

    def __init__(self, show_separators: bool = False, **kwargs):
        """
        Initialize the chat display container.

        Args:
            show_separators: Whether to show separators between messages
            **kwargs: Additional container arguments
        """
        super().__init__(**kwargs)
        self.messages: list[Message] = []
        self.show_separators = show_separators
        self._typing_indicator: TypingIndicator | None = None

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

            # Add separator between messages if enabled
            if self.show_separators and not is_last:
                separator = Static("", classes="message-separator")
                self.mount(separator)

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

    def show_typing_indicator(self, character_name: str = "AI") -> None:
        """
        Show the typing indicator animation.

        Args:
            character_name: Name of the AI character typing

        Example:
            >>> display.show_typing_indicator("Alice")
        """
        # Remove existing indicator if present
        self.hide_typing_indicator()

        # Create and mount new indicator
        self._typing_indicator = TypingIndicator(character_name, id="typing-indicator")
        self.mount(self._typing_indicator)
        self.scroll_end(animate=True)

    def hide_typing_indicator(self) -> None:
        """
        Hide the typing indicator animation.

        Example:
            >>> display.hide_typing_indicator()
        """
        if self._typing_indicator and self._typing_indicator.is_mounted:
            self._typing_indicator.remove()
        self._typing_indicator = None
