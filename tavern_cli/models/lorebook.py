"""
Lorebook (World Info) data models.

This module provides models for managing standalone lorebook files and
working with world information entries. It re-exports WorldInfoEntry and
CharacterBook from character.py for convenience.

Classes:
    WorldInfoBook: Standalone lorebook with entries and settings
    (WorldInfoEntry and CharacterBook are imported from character.py)
"""

from typing import Any
from pydantic import BaseModel, Field

# Re-export these from character.py for convenience
from tavern_cli.models.character import WorldInfoEntry, CharacterBook


class WorldInfoBook(BaseModel):
    """
    Standalone lorebook file with world information entries.

    This is the top-level structure for .json lorebook files. It's similar
    to CharacterBook but used for standalone lorebooks that aren't embedded
    in a character card.

    Attributes:
        name: Name of the lorebook (e.g., "Fantasy World Lore")
        description: Description of what the lorebook contains
        scan_depth: Number of recent messages to scan for keywords
        token_budget: Maximum tokens to allocate for lorebook entries
        recursive_scanning: Whether to scan activated entries for more keywords
        extensions: App-specific metadata
        entries: List of world info entries

    Example:
        >>> book = WorldInfoBook(
        ...     name="Fantasy World",
        ...     description="Lore for fantasy setting",
        ...     scan_depth=10,
        ...     token_budget=2048,
        ...     entries=[entry1, entry2]
        ... )
        >>> len(book.entries)
        2
    """

    name: str = Field(
        default="Lorebook",
        description="Name of this lorebook"
    )
    description: str = Field(
        default="",
        description="Description of lorebook's purpose"
    )
    scan_depth: int = Field(
        default=10,
        gt=0,
        description="Number of recent messages to scan for keywords"
    )
    token_budget: int = Field(
        default=2048,
        gt=0,
        description="Maximum tokens for lorebook entries"
    )
    recursive_scanning: bool = Field(
        default=False,
        description="Scan activated entries for additional keywords"
    )
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="App-specific metadata"
    )
    entries: list[WorldInfoEntry] = Field(
        default_factory=list,
        description="List of world info entries"
    )

    def get_enabled_entries(self) -> list[WorldInfoEntry]:
        """
        Get only the enabled entries from this lorebook.

        Returns:
            List of enabled WorldInfoEntry objects

        Example:
            >>> enabled = book.get_enabled_entries()
            >>> len(enabled)
            5
        """
        return [entry for entry in self.entries if entry.enabled]

    def get_constant_entries(self) -> list[WorldInfoEntry]:
        """
        Get entries marked as constant (always active).

        Constant entries bypass keyword matching and are always injected.

        Returns:
            List of constant WorldInfoEntry objects

        Example:
            >>> constants = book.get_constant_entries()
        """
        return [
            entry for entry in self.entries
            if entry.enabled and entry.constant
        ]

    @staticmethod
    def from_character_book(char_book: CharacterBook) -> "WorldInfoBook":
        """
        Convert a CharacterBook to a WorldInfoBook.

        Useful for treating embedded character lorebooks the same as
        standalone lorebook files.

        Args:
            char_book: CharacterBook instance from a character card

        Returns:
            WorldInfoBook instance with the same entries and settings

        Example:
            >>> char = load_character(path)
            >>> if char.data.character_book:
            ...     lorebook = WorldInfoBook.from_character_book(
            ...         char.data.character_book
            ...     )
        """
        return WorldInfoBook(
            name=char_book.name or "Character Lorebook",
            description=char_book.description or "",
            scan_depth=char_book.scan_depth,
            token_budget=char_book.token_budget,
            recursive_scanning=char_book.recursive_scanning,
            extensions=char_book.extensions,
            entries=char_book.entries
        )
