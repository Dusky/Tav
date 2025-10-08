"""
Character card storage management.

This module handles loading and saving character cards from PNG files with
embedded JSON data. Supports both Character Card V1 and V2 formats, automatically
converting V1 to V2 when loading.

Functions:
    load_character: Load character card from a PNG file
    save_character: Save character card to a PNG file with embedded JSON
    list_characters: List all character PNG files in a directory
    get_character_path: Get the full path to a character file
"""

import base64
import json
from pathlib import Path
from typing import Optional
from PIL import Image, PngImagePlugin

from tavern_cli.models.character import CharacterCard, convert_v1_to_v2


class CharacterStorageError(Exception):
    """
    Exception raised when character storage operations fail.

    Used for file I/O errors, missing data, or invalid formats.
    """
    pass


def load_character(file_path: Path) -> CharacterCard:
    """
    Load a character card from a PNG file with embedded JSON.

    Character cards follow the V2 specification and are stored in the 'chara'
    field of the PNG's metadata as base64-encoded JSON. This function handles
    both V1 (legacy) and V2 formats, automatically converting V1 to V2.

    Args:
        file_path: Path to the character PNG file

    Returns:
        CharacterCard instance with validated data

    Raises:
        CharacterStorageError: If file doesn't exist, has no character data,
                              or contains invalid JSON

    Example:
        >>> from pathlib import Path
        >>> card = load_character(Path("alice.png"))
        >>> print(card.data.name)
        'Alice'
        >>> card.spec
        'chara_card_v2'
    """
    # Check if file exists
    if not file_path.exists():
        raise CharacterStorageError(
            f"Character file not found: {file_path}"
        )

    # Check if it's a file (not a directory)
    if not file_path.is_file():
        raise CharacterStorageError(
            f"Path is not a file: {file_path}"
        )

    try:
        # Open the PNG image
        image = Image.open(file_path)
    except Exception as e:
        raise CharacterStorageError(
            f"Failed to open PNG file: {e}"
        )

    # Check for character data in the image metadata
    if not hasattr(image, 'info') or 'chara' not in image.info:
        raise CharacterStorageError(
            f"No character data found in {file_path.name}. "
            "Make sure this is a valid character card PNG."
        )

    try:
        # Decode the base64-encoded JSON
        chara_base64 = image.info['chara']
        chara_json_bytes = base64.b64decode(chara_base64)
        chara_dict = json.loads(chara_json_bytes)
    except (KeyError, ValueError, json.JSONDecodeError) as e:
        raise CharacterStorageError(
            f"Invalid character data format: {e}"
        )

    # Detect format version and convert if necessary
    if 'spec' in chara_dict:
        # V2 format - validate spec
        if chara_dict['spec'] != 'chara_card_v2':
            raise CharacterStorageError(
                f"Unknown character card spec: {chara_dict['spec']}"
            )
        character_data = chara_dict
    else:
        # V1 format - convert to V2
        converted_data = convert_v1_to_v2(chara_dict)
        character_data = {
            'spec': 'chara_card_v2',
            'spec_version': '2.0',
            'data': converted_data
        }

    # Validate with Pydantic model
    try:
        return CharacterCard.model_validate(character_data)
    except Exception as e:
        raise CharacterStorageError(
            f"Character data validation failed: {e}"
        )


def save_character(
    character: CharacterCard,
    avatar_image: Image.Image,
    output_path: Path
) -> None:
    """
    Save a character card to a PNG file with embedded JSON data.

    Embeds the character card data as base64-encoded JSON in the PNG's
    'chara' metadata field, following the V2 specification.

    Args:
        character: CharacterCard instance to save
        avatar_image: PIL Image to use as the avatar
        output_path: Path where the PNG file should be saved

    Raises:
        CharacterStorageError: If file cannot be written

    Example:
        >>> from PIL import Image
        >>> img = Image.open("avatar.png")
        >>> save_character(card, img, Path("alice.png"))
    """
    try:
        # Convert character to dictionary
        char_dict = character.model_dump(mode='json', exclude_none=False)

        # Encode to JSON
        char_json = json.dumps(char_dict, ensure_ascii=False)

        # Base64 encode
        char_base64 = base64.b64encode(char_json.encode('utf-8')).decode('ascii')

        # Create PNG info object
        png_info = PngImagePlugin.PngInfo()
        png_info.add_text('chara', char_base64)

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Save the image with embedded character data
        avatar_image.save(output_path, 'PNG', pnginfo=png_info)

    except Exception as e:
        raise CharacterStorageError(
            f"Failed to save character to {output_path}: {e}"
        )


def list_characters(directory: Path) -> list[str]:
    """
    List all character PNG files in a directory.

    Scans the specified directory for PNG files and returns their names
    (without the .png extension). Only returns files that exist and are
    actually PNG files.

    Args:
        directory: Path to the directory containing character files

    Returns:
        List of character names (filenames without .png extension),
        sorted alphabetically. Returns empty list if directory doesn't exist.

    Example:
        >>> chars = list_characters(Path("~/.tav/characters").expanduser())
        >>> print(chars)
        ['alice', 'gandalf', 'sherlock']
    """
    # Check if directory exists
    if not directory.exists():
        return []

    # Check if it's actually a directory
    if not directory.is_dir():
        return []

    # Find all PNG files
    character_files = []
    for file_path in directory.glob("*.png"):
        # Make sure it's a file
        if file_path.is_file():
            # Add name without extension
            character_files.append(file_path.stem)

    # Return sorted list
    return sorted(character_files)


def get_character_path(
    character_name: str,
    data_directory: Path
) -> Path:
    """
    Get the full path to a character file.

    Constructs the expected path for a character PNG file based on the
    character name and data directory. Automatically adds .png extension
    if not present.

    Args:
        character_name: Name of the character (with or without .png extension)
        data_directory: Root data directory (e.g., ~/.tav)

    Returns:
        Full path to the character PNG file

    Example:
        >>> path = get_character_path("alice", Path("~/.tav").expanduser())
        >>> print(path)
        PosixPath('/home/user/.tav/characters/alice.png')
    """
    # Add .png extension if not present
    if not character_name.endswith('.png'):
        character_name = f"{character_name}.png"

    # Construct full path
    return data_directory / "characters" / character_name


def find_character(
    character_name: str,
    data_directory: Path
) -> Optional[Path]:
    """
    Find a character file, checking various possible locations.

    Tries to locate a character PNG file by:
    1. Checking if character_name is an absolute path that exists
    2. Checking the characters directory in data_directory (case-insensitive)
    3. Checking current working directory

    The search is case-insensitive for character names since import_character()
    converts names to lowercase.

    Args:
        character_name: Name or path of the character
        data_directory: Root data directory

    Returns:
        Path to the character file if found, None otherwise

    Example:
        >>> path = find_character("alice", Path("~/.tav").expanduser())
        >>> if path:
        ...     card = load_character(path)
    """
    # Try as absolute path first
    direct_path = Path(character_name)
    if direct_path.exists() and direct_path.is_file():
        return direct_path

    # Try in characters directory (case-insensitive)
    # First try exact match
    char_path = get_character_path(character_name, data_directory)
    if char_path.exists():
        return char_path

    # Try lowercase version (since import converts to lowercase)
    char_path_lower = get_character_path(character_name.lower(), data_directory)
    if char_path_lower.exists():
        return char_path_lower

    # Try in current directory
    local_name = character_name if character_name.endswith('.png') else f"{character_name}.png"
    local_path = Path.cwd() / local_name
    if local_path.exists():
        return local_path

    # Not found
    return None


def import_character(
    source_path: Path,
    data_directory: Path
) -> str:
    """
    Import a character PNG file into the characters directory.

    Loads the character from the source file, validates it, then copies
    it to the characters directory with a sanitized filename based on
    the character's name.

    Args:
        source_path: Path to the source PNG file
        data_directory: Root data directory where character will be imported

    Returns:
        Name of the imported character (filename without extension)

    Raises:
        CharacterStorageError: If source file is invalid or copy fails

    Example:
        >>> name = import_character(
        ...     Path("/tmp/downloaded_character.png"),
        ...     Path("~/.tav").expanduser()
        ... )
        >>> print(f"Imported: {name}")
        'Imported: alice'
    """
    # Load and validate the character
    character = load_character(source_path)

    # Open the image
    try:
        image = Image.open(source_path)
    except Exception as e:
        raise CharacterStorageError(f"Failed to open image: {e}")

    # Sanitize the character name for use as filename
    # Remove special characters, replace spaces with underscores
    safe_name = "".join(
        c if c.isalnum() or c in ('-', '_') else '_'
        for c in character.data.name
    ).lower()

    # Make sure we have a valid name
    if not safe_name:
        safe_name = "character"

    # Construct destination path
    dest_path = get_character_path(safe_name, data_directory)

    # Save to characters directory
    save_character(character, image, dest_path)

    return safe_name
