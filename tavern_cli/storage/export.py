"""
Chat export functionality.

This module provides functions for exporting chat histories to various
formats: Markdown, plain text, and JSON.

Functions:
    export_markdown: Export chat to formatted Markdown
    export_text: Export chat to plain text
    export_json: Export chat to JSON format
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from tavern_cli.models.character import CharacterCard
from tavern_cli.models.message import Message, ChatMetadata


def export_markdown(
    messages: list[Message],
    character: CharacterCard,
    metadata: ChatMetadata,
    output_path: Optional[Path] = None
) -> str:
    """
    Export chat to formatted Markdown.

    Creates a clean, readable Markdown document with:
    - Character information header
    - Formatted message exchanges
    - Timestamps
    - Metadata footer

    Args:
        messages: List of chat messages
        character: Character card
        metadata: Chat metadata
        output_path: Optional path to save file (if None, returns string)

    Returns:
        Markdown-formatted string

    Example:
        >>> md = export_markdown(messages, character, metadata)
        >>> print(md[:100])
        # Chat with Alice
        **Character:** Alice
        ...
    """
    lines = []

    # Header
    lines.append(f"# Chat with {character.data.name}")
    lines.append("")
    lines.append(f"**Character:** {character.data.name}")

    if character.data.creator:
        lines.append(f"**Creator:** {character.data.creator}")

    lines.append(f"**User:** {metadata.user_name}")
    lines.append(f"**Started:** {metadata.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Messages:** {len(messages)}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Character description (if available)
    if character.data.description:
        lines.append("## Character Description")
        lines.append("")
        lines.append(character.data.description)
        lines.append("")
        lines.append("---")
        lines.append("")

    # Messages
    lines.append("## Conversation")
    lines.append("")

    for msg in messages:
        # Format timestamp
        timestamp = msg.created_at.strftime("%H:%M:%S")

        # Determine speaker
        speaker = msg.name

        # Get message text (current swipe)
        text = msg.get_text()

        # Format message
        lines.append(f"### {speaker} `{timestamp}`")
        lines.append("")
        lines.append(text)
        lines.append("")

        # Add swipe info if multiple swipes
        if msg.get_swipe_count() > 1:
            swipe_num = msg.swipe_id + 1
            total_swipes = msg.get_swipe_count()
            lines.append(f"*[Swipe {swipe_num}/{total_swipes}]*")
            lines.append("")

    # Footer
    lines.append("---")
    lines.append("")
    lines.append(f"*Exported from Tav on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")

    # Join lines
    markdown = "\n".join(lines)

    # Save to file if path provided
    if output_path:
        output_path.write_text(markdown, encoding="utf-8")

    return markdown


def export_text(
    messages: list[Message],
    character: CharacterCard,
    metadata: ChatMetadata,
    output_path: Optional[Path] = None
) -> str:
    """
    Export chat to plain text.

    Creates a simple, readable plain text file with:
    - Header with basic info
    - Message exchanges with timestamps
    - Clean formatting for easy reading

    Args:
        messages: List of chat messages
        character: Character card
        metadata: Chat metadata
        output_path: Optional path to save file (if None, returns string)

    Returns:
        Plain text string

    Example:
        >>> txt = export_text(messages, character, metadata)
    """
    lines = []

    # Header
    lines.append("=" * 70)
    lines.append(f"CHAT WITH {character.data.name.upper()}")
    lines.append("=" * 70)
    lines.append("")
    lines.append(f"Character: {character.data.name}")

    if character.data.creator:
        lines.append(f"Creator:   {character.data.creator}")

    lines.append(f"User:      {metadata.user_name}")
    lines.append(f"Started:   {metadata.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"Messages:  {len(messages)}")
    lines.append("")
    lines.append("-" * 70)
    lines.append("")

    # Messages
    for i, msg in enumerate(messages, 1):
        # Format timestamp
        timestamp = msg.created_at.strftime("%Y-%m-%d %H:%M:%S")

        # Determine speaker
        speaker = msg.name

        # Get message text (current swipe)
        text = msg.get_text()

        # Format message
        lines.append(f"[{timestamp}] {speaker}:")
        lines.append("")

        # Indent message text
        for line in text.split("\n"):
            lines.append(f"  {line}")

        lines.append("")

        # Add swipe info if multiple swipes
        if msg.get_swipe_count() > 1:
            swipe_num = msg.swipe_id + 1
            total_swipes = msg.get_swipe_count()
            lines.append(f"  (Swipe {swipe_num}/{total_swipes})")
            lines.append("")

        # Separator between messages
        if i < len(messages):
            lines.append("")

    # Footer
    lines.append("-" * 70)
    lines.append(f"Exported from Tav on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 70)

    # Join lines
    text_content = "\n".join(lines)

    # Save to file if path provided
    if output_path:
        output_path.write_text(text_content, encoding="utf-8")

    return text_content


def export_json(
    messages: list[Message],
    character: CharacterCard,
    metadata: ChatMetadata,
    output_path: Optional[Path] = None,
    include_all_swipes: bool = True
) -> str:
    """
    Export chat to JSON format.

    Creates a complete JSON export with:
    - Character data
    - Chat metadata
    - All messages (optionally including all swipes)

    Args:
        messages: List of chat messages
        character: Character card
        metadata: Chat metadata
        output_path: Optional path to save file (if None, returns string)
        include_all_swipes: If True, include all swipes for each message

    Returns:
        JSON string

    Example:
        >>> json_str = export_json(messages, character, metadata)
    """
    # Build export structure
    export_data = {
        "export_info": {
            "exported_at": datetime.now().isoformat(),
            "exported_from": "Tav",
            "version": "1.0"
        },
        "character": {
            "name": character.data.name,
            "description": character.data.description,
            "personality": character.data.personality,
            "scenario": character.data.scenario,
            "first_mes": character.data.first_mes,
            "creator": character.data.creator,
            "tags": character.data.tags,
        },
        "metadata": {
            "user_name": metadata.user_name,
            "character_name": metadata.character_name,
            "created_at": metadata.created_at.isoformat(),
            "updated_at": metadata.updated_at.isoformat(),
            "message_count": len(messages)
        },
        "messages": []
    }

    # Add messages
    for msg in messages:
        msg_data = {
            "name": msg.name,
            "is_user": msg.is_user,
            "created_at": msg.created_at.isoformat(),
            "generation_info": msg.generation_info
        }

        if include_all_swipes:
            # Include all swipes
            msg_data["swipes"] = msg.swipes
            msg_data["swipe_id"] = msg.swipe_id
        else:
            # Only include current swipe
            msg_data["text"] = msg.get_text()

        export_data["messages"].append(msg_data)

    # Convert to JSON
    json_str = json.dumps(export_data, indent=2, ensure_ascii=False)

    # Save to file if path provided
    if output_path:
        output_path.write_text(json_str, encoding="utf-8")

    return json_str


def get_export_filename(
    character_name: str,
    format: str = "md",
    timestamp: Optional[datetime] = None
) -> str:
    """
    Generate a filename for an exported chat.

    Args:
        character_name: Name of the character
        format: Export format (md, txt, json)
        timestamp: Optional timestamp (defaults to now)

    Returns:
        Filename string

    Example:
        >>> get_export_filename("Alice", "md")
        'alice-2024-01-15@14h30m00s.md'
    """
    if timestamp is None:
        timestamp = datetime.now()

    # Clean character name for filename
    safe_name = character_name.lower().replace(" ", "-")
    safe_name = "".join(c for c in safe_name if c.isalnum() or c == "-")

    # Format timestamp
    time_str = timestamp.strftime("%Y-%m-%d@%Hh%Mm%Ss")

    return f"{safe_name}-{time_str}.{format}"
