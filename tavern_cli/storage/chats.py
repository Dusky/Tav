"""
Chat history persistence using JSONL format.

This module handles saving and loading chat histories to/from JSONL files.
Each chat file contains one JSON object per line:
- Line 1: ChatMetadata (header with user_name, character_name, etc.)
- Lines 2+: Message objects (one per line)

Functions:
    load_chat: Load chat history from a JSONL file
    save_message: Append a message to a chat file
    create_new_chat: Create a new chat file with metadata
    list_chats: List all chat files for a character
    get_chat_path: Get the full path to a chat file
    delete_chat: Delete a chat file
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Optional
import aiofiles

from tavern_cli.models.message import Message, ChatMetadata


class ChatStorageError(Exception):
    """
    Exception raised when chat storage operations fail.

    Used for file I/O errors, invalid JSONL format, or missing data.
    """
    pass


async def load_chat(file_path: Path) -> tuple[ChatMetadata, list[Message]]:
    """
    Load a chat history from a JSONL file.

    Reads the chat file line by line, parsing the first line as ChatMetadata
    and subsequent lines as Message objects.

    Args:
        file_path: Path to the JSONL chat file

    Returns:
        Tuple of (ChatMetadata, list of Message objects)

    Raises:
        ChatStorageError: If file doesn't exist or contains invalid data

    Example:
        >>> metadata, messages = await load_chat(Path("alice-chat.jsonl"))
        >>> print(metadata.character_name)
        'Alice'
        >>> len(messages)
        10
    """
    # Check if file exists
    if not file_path.exists():
        raise ChatStorageError(
            f"Chat file not found: {file_path}"
        )

    # Check if it's a file
    if not file_path.is_file():
        raise ChatStorageError(
            f"Path is not a file: {file_path}"
        )

    try:
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
            lines = await f.readlines()
    except Exception as e:
        raise ChatStorageError(
            f"Failed to read chat file: {e}"
        )

    # File must have at least the header line
    if not lines:
        raise ChatStorageError(
            f"Chat file is empty: {file_path}"
        )

    # Parse header (first line)
    try:
        header_data = json.loads(lines[0])
        metadata = ChatMetadata.model_validate(header_data)
    except (json.JSONDecodeError, Exception) as e:
        raise ChatStorageError(
            f"Invalid chat metadata in first line: {e}"
        )

    # Parse messages (remaining lines)
    messages = []
    for line_num, line in enumerate(lines[1:], start=2):
        # Skip empty lines
        line = line.strip()
        if not line:
            continue

        try:
            message_data = json.loads(line)
            message = Message.model_validate(message_data)
            messages.append(message)
        except (json.JSONDecodeError, Exception) as e:
            raise ChatStorageError(
                f"Invalid message data at line {line_num}: {e}"
            )

    return metadata, messages


async def save_message(file_path: Path, message: Message) -> None:
    """
    Append a message to a chat JSONL file.

    Adds a new message as a JSON line to the end of the chat file.
    The file must already exist (use create_new_chat to initialize).

    Args:
        file_path: Path to the JSONL chat file
        message: Message object to append

    Raises:
        ChatStorageError: If file doesn't exist or write fails

    Example:
        >>> msg = Message.create_user_message("You", "Hello!")
        >>> await save_message(Path("chat.jsonl"), msg)
    """
    # Check if file exists
    if not file_path.exists():
        raise ChatStorageError(
            f"Chat file not found: {file_path}. Use create_new_chat first."
        )

    try:
        # Convert message to JSON (one line, no indentation)
        message_json = message.model_dump_json(exclude_none=False)

        # Append to file
        async with aiofiles.open(file_path, 'a', encoding='utf-8') as f:
            await f.write(message_json + '\n')

    except Exception as e:
        raise ChatStorageError(
            f"Failed to save message: {e}"
        )


async def create_new_chat(
    file_path: Path,
    user_name: str,
    character_name: str
) -> ChatMetadata:
    """
    Create a new chat file with metadata header.

    Initializes a new JSONL chat file with the metadata header as the
    first line. Creates parent directories if they don't exist.

    Args:
        file_path: Path where the chat file should be created
        user_name: Display name of the user
        character_name: Display name of the character

    Returns:
        ChatMetadata object that was written to the file

    Raises:
        ChatStorageError: If file already exists or write fails

    Example:
        >>> meta = await create_new_chat(
        ...     Path("alice-chat.jsonl"),
        ...     "You",
        ...     "Alice"
        ... )
    """
    # Check if file already exists
    if file_path.exists():
        raise ChatStorageError(
            f"Chat file already exists: {file_path}"
        )

    try:
        # Create parent directories if needed
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Create metadata
        metadata = ChatMetadata.create_new(user_name, character_name)

        # Write metadata as first line
        metadata_json = metadata.model_dump_json(exclude_none=False)

        async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
            await f.write(metadata_json + '\n')

        return metadata

    except Exception as e:
        raise ChatStorageError(
            f"Failed to create chat file: {e}"
        )


async def update_chat_file(
    file_path: Path,
    metadata: ChatMetadata,
    messages: list[Message]
) -> None:
    """
    Rewrite an entire chat file with updated metadata and messages.

    Use this when you need to modify existing messages (e.g., changing
    active swipe) or update metadata. This rewrites the entire file.

    Args:
        file_path: Path to the JSONL chat file
        metadata: Updated ChatMetadata
        messages: Complete list of messages

    Raises:
        ChatStorageError: If write fails

    Example:
        >>> # Change active swipe on a message
        >>> metadata, messages = await load_chat(path)
        >>> messages[-1].set_active_swipe(1)
        >>> await update_chat_file(path, metadata, messages)
    """
    try:
        # Create parent directories if needed
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Write everything to file
        async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
            # Write metadata header
            metadata_json = metadata.model_dump_json(exclude_none=False)
            await f.write(metadata_json + '\n')

            # Write all messages
            for message in messages:
                message_json = message.model_dump_json(exclude_none=False)
                await f.write(message_json + '\n')

    except Exception as e:
        raise ChatStorageError(
            f"Failed to update chat file: {e}"
        )


def list_chats(character_name: str, data_directory: Path) -> list[str]:
    """
    List all chat files for a specific character.

    Returns a list of chat filenames (without extension) for the specified
    character, sorted by modification time (newest first).

    Args:
        character_name: Name of the character
        data_directory: Root data directory (e.g., ~/.tav)

    Returns:
        List of chat IDs (filenames without .jsonl extension),
        sorted by modification time (newest first)

    Example:
        >>> chats = list_chats("alice", Path("~/.tav").expanduser())
        >>> print(chats)
        ['alice-2024-01-16@10h15m30s', 'alice-2024-01-15@14h30m00s']
    """
    # Get character's chat directory
    chat_dir = data_directory / "chats" / character_name.lower()

    # Check if directory exists
    if not chat_dir.exists() or not chat_dir.is_dir():
        return []

    # Find all JSONL files
    chat_files = []
    for file_path in chat_dir.glob("*.jsonl"):
        if file_path.is_file():
            # Store (filename_without_ext, modification_time) tuples
            chat_files.append((
                file_path.stem,
                file_path.stat().st_mtime
            ))

    # Sort by modification time (newest first)
    chat_files.sort(key=lambda x: x[1], reverse=True)

    # Return just the filenames
    return [name for name, _ in chat_files]


def get_chat_path(
    character_name: str,
    chat_id: str,
    data_directory: Path
) -> Path:
    """
    Get the full path to a chat file.

    Constructs the expected path for a chat JSONL file based on the
    character name and chat ID.

    Args:
        character_name: Name of the character
        chat_id: Unique chat identifier (usually includes timestamp)
        data_directory: Root data directory

    Returns:
        Full path to the chat JSONL file

    Example:
        >>> path = get_chat_path(
        ...     "alice",
        ...     "alice-2024-01-15@14h30m00s",
        ...     Path("~/.tav").expanduser()
        ... )
    """
    # Normalize character name
    char_name = character_name.lower()

    # Add .jsonl extension if not present
    if not chat_id.endswith('.jsonl'):
        chat_id = f"{chat_id}.jsonl"

    # Construct full path: data_dir/chats/character_name/chat_id.jsonl
    return data_directory / "chats" / char_name / chat_id


def generate_chat_id(character_name: str) -> str:
    """
    Generate a unique chat ID based on character name and timestamp.

    Creates a chat ID in the format: "charactername-YYYY-MM-DD@HHhMMmSSs"

    Args:
        character_name: Name of the character

    Returns:
        Unique chat identifier

    Example:
        >>> chat_id = generate_chat_id("Alice")
        >>> print(chat_id)
        'alice-2024-01-15@14h30m00s'
    """
    # Normalize character name (lowercase, replace spaces)
    normalized_name = character_name.lower().replace(' ', '_')

    # Generate timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d@%Hh%Mm%Ss")

    # Combine
    return f"{normalized_name}-{timestamp}"


async def delete_chat(file_path: Path) -> None:
    """
    Delete a chat file.

    Args:
        file_path: Path to the chat file to delete

    Raises:
        ChatStorageError: If file doesn't exist or deletion fails

    Example:
        >>> await delete_chat(Path("~/.tav/chats/alice/old-chat.jsonl"))
    """
    if not file_path.exists():
        raise ChatStorageError(
            f"Chat file not found: {file_path}"
        )

    try:
        file_path.unlink()
    except Exception as e:
        raise ChatStorageError(
            f"Failed to delete chat file: {e}"
        )


def get_latest_chat_path(
    character_name: str,
    data_directory: Path
) -> Optional[Path]:
    """
    Get the path to the most recently modified chat for a character.

    Args:
        character_name: Name of the character
        data_directory: Root data directory

    Returns:
        Path to the latest chat file, or None if no chats exist

    Example:
        >>> path = get_latest_chat_path("alice", Path("~/.tav").expanduser())
        >>> if path:
        ...     metadata, messages = await load_chat(path)
    """
    chats = list_chats(character_name, data_directory)

    if not chats:
        return None

    # First chat in list is the newest (list_chats sorts by mtime)
    latest_chat_id = chats[0]
    return get_chat_path(character_name, latest_chat_id, data_directory)
