"""
Message and chat history models.

This module provides data structures for managing chat messages with support
for swipes (alternative AI responses), metadata tracking, and JSONL serialization.

Classes:
    SwipeInfo: Metadata about a single swipe generation
    Message: A single chat message with swipe support
    ChatMetadata: Header information for a chat session
"""

from typing import Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class SwipeInfo(BaseModel):
    """
    Metadata about a single swipe (alternative response) generation.

    Each swipe can have its own metadata tracking when it was generated,
    which model was used, token counts, and other generation details.

    Attributes:
        send_date: Unix timestamp (milliseconds) when swipe was generated
        gen_started: Unix timestamp (milliseconds) when generation started
        gen_finished: Unix timestamp (milliseconds) when generation completed
        extra: Additional metadata (API provider, model, token count, etc.)

    Example:
        >>> info = SwipeInfo(
        ...     send_date=1705329001000,
        ...     gen_started=1705329001000,
        ...     gen_finished=1705329003500,
        ...     extra={"api": "openai", "model": "gpt-4", "token_count": 67}
        ... )
        >>> info.extra["model"]
        'gpt-4'
    """

    send_date: int = Field(
        description="Unix timestamp in milliseconds when swipe was created"
    )
    gen_started: int = Field(
        description="Unix timestamp in milliseconds when generation started"
    )
    gen_finished: int = Field(
        description="Unix timestamp in milliseconds when generation finished"
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata (api, model, token_count, etc.)"
    )


class Message(BaseModel):
    """
    A single chat message with support for swipes (alternative responses).

    Messages can be from either the user or the AI character. AI messages
    support "swipes" - alternative responses that can be cycled through.
    This allows trying different responses without losing previous ones.

    Attributes:
        name: Display name of the sender (character name or user name)
        is_user: True if sent by user, False if from AI character
        mes: Current active message text (determined by swipe_id)
        send_date: Formatted timestamp string (YYYY-MM-DD@HHhMMmSSs)
        swipe_id: Index of currently active swipe (0-based)
        swipes: List of all alternative message texts
        swipe_info: Metadata for each swipe (parallel to swipes list)
        extra: Additional metadata (API info, model, tokens, etc.)

    Example:
        >>> msg = Message(
        ...     name="Alice",
        ...     is_user=False,
        ...     mes="Hello!",
        ...     send_date="2024-01-15@14h30m00s",
        ...     swipe_id=0,
        ...     swipes=["Hello!", "Greetings!"],
        ... )
        >>> msg.get_active_swipe()
        'Hello!'
        >>> msg.swipe_count()
        2
    """

    name: str = Field(
        description="Display name of the message sender"
    )
    is_user: bool = Field(
        description="True if this is a user message, False if from AI"
    )
    mes: str = Field(
        description="The current active message text"
    )
    send_date: str = Field(
        description="Timestamp in format YYYY-MM-DD@HHhMMmSSs"
    )
    swipe_id: int = Field(
        default=0,
        description="Index of the currently active swipe (0-based)"
    )
    swipes: list[str] = Field(
        default_factory=list,
        description="List of all alternative message texts"
    )
    swipe_info: list[SwipeInfo] = Field(
        default_factory=list,
        description="Metadata for each swipe (parallel to swipes list)"
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata (api, model, token_count, etc.)"
    )

    def get_active_swipe(self) -> str:
        """
        Get the currently active swipe text.

        Returns the swipe at the current swipe_id index. Falls back to
        the mes field if swipes list is empty or index is invalid.

        Returns:
            The current swipe text

        Example:
            >>> msg.swipe_id = 1
            >>> msg.get_active_swipe()
            'Greetings!'
        """
        # If no swipes, return the mes field
        if not self.swipes:
            return self.mes

        # Validate swipe_id is in range
        if 0 <= self.swipe_id < len(self.swipes):
            return self.swipes[self.swipe_id]

        # Fall back to first swipe if index invalid
        return self.swipes[0] if self.swipes else self.mes

    def swipe_count(self) -> int:
        """
        Get the total number of swipes for this message.

        Returns:
            Number of alternative responses available

        Example:
            >>> msg.swipe_count()
            2
        """
        return len(self.swipes)

    def add_swipe(self, text: str, metadata: Optional[dict[str, Any]] = None) -> None:
        """
        Add a new swipe (alternative response) to this message.

        Appends a new alternative text to the swipes list and creates
        corresponding metadata. Automatically sets the new swipe as active.

        Args:
            text: The alternative message text to add
            metadata: Optional metadata dict with api, model, token_count, etc.

        Example:
            >>> msg.add_swipe("How are you today?", {"model": "gpt-4"})
            >>> msg.swipe_count()
            3
            >>> msg.swipe_id
            2
        """
        # Add the swipe text
        self.swipes.append(text)

        # Create swipe info with timestamps
        now_ms = int(datetime.now().timestamp() * 1000)
        swipe_info = SwipeInfo(
            send_date=now_ms,
            gen_started=now_ms,
            gen_finished=now_ms,
            extra=metadata or {}
        )
        self.swipe_info.append(swipe_info)

        # Set new swipe as active
        self.swipe_id = len(self.swipes) - 1

        # Update mes field to match active swipe
        self.mes = text

    def set_active_swipe(self, index: int) -> bool:
        """
        Change which swipe is currently active.

        Sets the swipe_id to the specified index and updates the mes
        field to match. Returns False if index is out of range.

        Args:
            index: Index of the swipe to make active (0-based)

        Returns:
            True if swipe was changed, False if index invalid

        Example:
            >>> msg.set_active_swipe(1)
            True
            >>> msg.get_active_swipe()
            'Greetings!'
        """
        # Validate index
        if not self.swipes or index < 0 or index >= len(self.swipes):
            return False

        # Update swipe_id and mes
        self.swipe_id = index
        self.mes = self.swipes[index]
        return True

    def next_swipe(self) -> bool:
        """
        Move to the next swipe in the list.

        Does NOT wrap around - if on last swipe, stays on last swipe.

        Returns:
            True if swipe was changed, False if no swipes or already on last

        Example:
            >>> msg.next_swipe()
            True
        """
        if not self.swipes:
            return False

        # Don't wrap around - stay on last swipe
        if self.swipe_id >= len(self.swipes) - 1:
            return False

        return self.set_active_swipe(self.swipe_id + 1)

    def previous_swipe(self) -> bool:
        """
        Move to the previous swipe in the list.

        Does NOT wrap around - if on first swipe, stays on first swipe.

        Returns:
            True if swipe was changed, False if no swipes or already on first

        Example:
            >>> msg.previous_swipe()
            True
        """
        if not self.swipes:
            return False

        # Don't wrap around - stay on first swipe
        if self.swipe_id <= 0:
            return False

        return self.set_active_swipe(self.swipe_id - 1)

    def cycle_swipe(self, direction: int) -> bool:
        """
        Navigate to next or previous swipe based on direction.

        Convenience method that calls next_swipe() or previous_swipe()
        based on the direction parameter.

        Args:
            direction: 1 for next, -1 for previous

        Returns:
            True if swipe was changed, False otherwise

        Example:
            >>> msg.cycle_swipe(1)   # Next swipe
            True
            >>> msg.cycle_swipe(-1)  # Previous swipe
            True
        """
        if direction > 0:
            return self.next_swipe()
        elif direction < 0:
            return self.previous_swipe()
        return False

    def get_swipe_count(self) -> int:
        """
        Get the total number of swipes for this message.

        Alias for swipe_count() for consistency with spec.

        Returns:
            Number of alternative responses available

        Example:
            >>> msg.get_swipe_count()
            2
        """
        return self.swipe_count()

    @staticmethod
    def create_user_message(name: str, text: str) -> "Message":
        """
        Create a new user message.

        Convenience factory method for creating user messages with
        proper timestamp formatting.

        Args:
            name: User's display name
            text: Message text

        Returns:
            New Message instance for a user message

        Example:
            >>> msg = Message.create_user_message("You", "Hello!")
            >>> msg.is_user
            True
        """
        # Format timestamp as YYYY-MM-DD@HHhMMmSSs
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d@%Hh%Mm%Ss")

        return Message(
            name=name,
            is_user=True,
            mes=text,
            send_date=timestamp,
            swipe_id=0,
            swipes=[text],
            swipe_info=[],
            extra={}
        )

    @staticmethod
    def create_character_message(
        name: str,
        text: str,
        metadata: Optional[dict[str, Any]] = None
    ) -> "Message":
        """
        Create a new AI character message.

        Convenience factory method for creating character messages with
        proper timestamp formatting and metadata.

        Args:
            name: Character's display name
            text: Message text
            metadata: Optional metadata (api, model, token_count, etc.)

        Returns:
            New Message instance for a character message

        Example:
            >>> msg = Message.create_character_message(
            ...     "Alice",
            ...     "Hello!",
            ...     {"api": "openai", "model": "gpt-4"}
            ... )
            >>> msg.is_user
            False
        """
        # Format timestamp as YYYY-MM-DD@HHhMMmSSs
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d@%Hh%Mm%Ss")
        now_ms = int(now.timestamp() * 1000)

        # Create swipe info for the initial message
        swipe_info = SwipeInfo(
            send_date=now_ms,
            gen_started=now_ms,
            gen_finished=now_ms,
            extra=metadata or {}
        )

        return Message(
            name=name,
            is_user=False,
            mes=text,
            send_date=timestamp,
            swipe_id=0,
            swipes=[text],
            swipe_info=[swipe_info],
            extra=metadata or {}
        )


class ChatMetadata(BaseModel):
    """
    Metadata for a chat session.

    This is stored in the first line of the JSONL chat file and contains
    information about the participants and chat-level settings.

    Attributes:
        user_name: Display name of the user
        character_name: Display name of the character
        create_date: Timestamp when chat was created (YYYY-MM-DD@HHhMMmSSs)
        chat_metadata: Additional chat-level settings (notes, intervals, etc.)

    Example:
        >>> meta = ChatMetadata(
        ...     user_name="You",
        ...     character_name="Alice",
        ...     create_date="2024-01-15@14h30m00s",
        ...     chat_metadata={"note_prompt": "Remember Alice is 300 years old"}
        ... )
        >>> meta.character_name
        'Alice'
    """

    user_name: str = Field(
        description="Display name of the user in this chat"
    )
    character_name: str = Field(
        description="Display name of the character in this chat"
    )
    create_date: str = Field(
        description="Timestamp when chat was created (YYYY-MM-DD@HHhMMmSSs)"
    )
    chat_metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional chat settings (notes, intervals, etc.)"
    )

    @staticmethod
    def create_new(user_name: str, character_name: str) -> "ChatMetadata":
        """
        Create metadata for a new chat session.

        Args:
            user_name: Display name of the user
            character_name: Display name of the character

        Returns:
            New ChatMetadata instance with current timestamp

        Example:
            >>> meta = ChatMetadata.create_new("You", "Alice")
            >>> meta.user_name
            'You'
        """
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d@%Hh%Mm%Ss")

        return ChatMetadata(
            user_name=user_name,
            character_name=character_name,
            create_date=timestamp,
            chat_metadata={
                "note_prompt": "",
                "note_interval": 1,
                "note_position": 0,
                "note_depth": 4
            }
        )
