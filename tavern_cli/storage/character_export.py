"""
Character export utilities.

This module provides functions for exporting character cards to various formats
(JSON, PNG) for compatibility with other applications like SillyTavern.

Functions:
    export_character_json: Export character card as JSON file
    export_character_png: Export character card as PNG with embedded data
"""

import json
from pathlib import Path
from PIL import Image

from tavern_cli.models.character import CharacterCard
from tavern_cli.storage.characters import save_character


class CharacterExportError(Exception):
    """
    Exception raised when character export operations fail.

    Used for file I/O errors or invalid export paths.
    """
    pass


def export_character_json(character: CharacterCard, output_path: Path) -> None:
    """
    Export a character card as a JSON file.

    Saves the character data in V2 format as a JSON file. This format
    is compatible with SillyTavern and other character card tools.

    Args:
        character: CharacterCard instance to export
        output_path: Path where the JSON file should be saved

    Raises:
        CharacterExportError: If file cannot be written

    Example:
        >>> character = load_character(Path("alice.png"))
        >>> export_character_json(character, Path("alice.json"))
    """
    try:
        # Convert character to dictionary
        char_dict = character.model_dump(mode='json', exclude_none=False)

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write JSON to file with pretty formatting
        with output_path.open('w', encoding='utf-8') as f:
            json.dump(char_dict, f, ensure_ascii=False, indent=2)

    except Exception as e:
        raise CharacterExportError(
            f"Failed to export character to JSON: {e}"
        )


def export_character_png(
    character: CharacterCard,
    avatar_image: Image.Image,
    output_path: Path
) -> None:
    """
    Export a character card as a PNG file with embedded JSON data.

    Embeds the character card data as base64-encoded JSON in the PNG's
    'chara' metadata field, following the V2 specification. This format
    is compatible with SillyTavern and other character card tools.

    Args:
        character: CharacterCard instance to export
        avatar_image: PIL Image to use as the avatar
        output_path: Path where the PNG file should be saved

    Raises:
        CharacterExportError: If file cannot be written

    Example:
        >>> character = load_character(Path("alice.png"))
        >>> avatar = Image.open(Path("alice.png"))
        >>> export_character_png(character, avatar, Path("alice_export.png"))
    """
    try:
        # Use existing save_character function which handles embedding
        save_character(character, avatar_image, output_path)

    except Exception as e:
        raise CharacterExportError(
            f"Failed to export character to PNG: {e}"
        )
