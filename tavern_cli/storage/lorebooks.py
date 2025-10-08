"""
Lorebook (World Info) storage operations.

This module handles loading and saving standalone lorebook JSON files,
as well as extracting embedded lorebooks from character cards.

Functions:
    load_lorebook: Load a lorebook from JSON file
    save_lorebook: Save a lorebook to JSON file
    list_lorebooks: List available lorebook files
    load_embedded_lorebook: Extract lorebook from character
"""

import json
from pathlib import Path
from typing import Optional

from tavern_cli.models.lorebook import WorldInfoBook
from tavern_cli.models.character import CharacterCard


class LorebookStorageError(Exception):
    """
    Exception raised when lorebook storage operations fail.

    Used for file I/O errors, invalid JSON, or missing data.
    """
    pass


def load_lorebook(file_path: Path) -> WorldInfoBook:
    """
    Load a lorebook from a JSON file.

    Reads a standalone lorebook file and validates it against the
    WorldInfoBook schema.

    Args:
        file_path: Path to the lorebook JSON file

    Returns:
        WorldInfoBook instance loaded from the file

    Raises:
        LorebookStorageError: If file doesn't exist or contains invalid data

    Example:
        >>> lorebook = load_lorebook(Path("fantasy-world.json"))
        >>> print(lorebook.name)
        'Fantasy World Lore'
    """
    # Check if file exists
    if not file_path.exists():
        raise LorebookStorageError(
            f"Lorebook file not found: {file_path}"
        )

    # Check if it's a file
    if not file_path.is_file():
        raise LorebookStorageError(
            f"Path is not a file: {file_path}"
        )

    try:
        # Read and parse JSON
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Validate and create WorldInfoBook
        lorebook = WorldInfoBook.model_validate(data)

        return lorebook

    except json.JSONDecodeError as e:
        raise LorebookStorageError(
            f"Invalid JSON in lorebook file: {e}"
        )
    except Exception as e:
        raise LorebookStorageError(
            f"Failed to load lorebook: {e}"
        )


def save_lorebook(lorebook: WorldInfoBook, file_path: Path) -> None:
    """
    Save a lorebook to a JSON file.

    Serializes the lorebook to JSON with proper formatting.

    Args:
        lorebook: WorldInfoBook instance to save
        file_path: Path where the JSON file should be saved

    Raises:
        LorebookStorageError: If write fails

    Example:
        >>> save_lorebook(lorebook, Path("my-world.json"))
    """
    try:
        # Create parent directories if needed
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert to dict and write JSON
        lorebook_dict = lorebook.model_dump(exclude_none=False)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(lorebook_dict, f, indent=2, ensure_ascii=False)

    except Exception as e:
        raise LorebookStorageError(
            f"Failed to save lorebook to {file_path}: {e}"
        )


def list_lorebooks(data_directory: Path) -> list[str]:
    """
    List all available lorebook JSON files.

    Scans the lorebooks directory for .json files and returns their names
    (without extension), sorted alphabetically.

    Args:
        data_directory: Root data directory (e.g., ~/.tav)

    Returns:
        List of lorebook names (filenames without .json extension),
        sorted alphabetically

    Example:
        >>> lorebooks = list_lorebooks(Path("~/.tav").expanduser())
        >>> print(lorebooks)
        ['fantasy-world', 'sci-fi-setting', 'modern-world']
    """
    # Get lorebooks directory
    lorebook_dir = data_directory / "lorebooks"

    # Check if directory exists
    if not lorebook_dir.exists() or not lorebook_dir.is_dir():
        return []

    # Find all JSON files
    lorebook_files = []
    for file_path in lorebook_dir.glob("*.json"):
        if file_path.is_file():
            # Add name without extension
            lorebook_files.append(file_path.stem)

    # Return sorted list
    return sorted(lorebook_files)


def get_lorebook_path(
    lorebook_name: str,
    data_directory: Path
) -> Path:
    """
    Get the full path to a lorebook file.

    Constructs the expected path for a lorebook JSON file. Automatically
    adds .json extension if not present.

    Args:
        lorebook_name: Name of the lorebook (with or without .json)
        data_directory: Root data directory

    Returns:
        Full path to the lorebook JSON file

    Example:
        >>> path = get_lorebook_path("fantasy-world", Path("~/.tav").expanduser())
        >>> print(path)
        PosixPath('/home/user/.tav/lorebooks/fantasy-world.json')
    """
    # Add .json extension if not present
    if not lorebook_name.endswith('.json'):
        lorebook_name = f"{lorebook_name}.json"

    # Construct full path
    return data_directory / "lorebooks" / lorebook_name


def load_embedded_lorebook(character: CharacterCard) -> Optional[WorldInfoBook]:
    """
    Extract and load the embedded lorebook from a character card.

    If the character has a character_book field, converts it to a
    WorldInfoBook for use with the lorebook system.

    Args:
        character: CharacterCard instance to extract lorebook from

    Returns:
        WorldInfoBook if character has embedded lorebook, None otherwise

    Example:
        >>> character = load_character(path)
        >>> lorebook = load_embedded_lorebook(character)
        >>> if lorebook:
        ...     print(f"Loaded {len(lorebook.entries)} entries")
    """
    # Check if character has embedded lorebook
    if not character.data.character_book:
        return None

    # Check if it has entries
    if not character.data.character_book.entries:
        return None

    # Convert CharacterBook to WorldInfoBook
    return WorldInfoBook.from_character_book(character.data.character_book)


def find_lorebook(
    lorebook_name: str,
    data_directory: Path
) -> Optional[Path]:
    """
    Find a lorebook file, checking if it exists.

    Args:
        lorebook_name: Name or path of the lorebook
        data_directory: Root data directory

    Returns:
        Path to the lorebook file if found, None otherwise

    Example:
        >>> path = find_lorebook("fantasy-world", Path("~/.tav").expanduser())
        >>> if path:
        ...     lorebook = load_lorebook(path)
    """
    # Try as absolute path first
    direct_path = Path(lorebook_name)
    if direct_path.exists() and direct_path.is_file():
        return direct_path

    # Try in lorebooks directory
    lorebook_path = get_lorebook_path(lorebook_name, data_directory)
    if lorebook_path.exists():
        return lorebook_path

    # Not found
    return None
