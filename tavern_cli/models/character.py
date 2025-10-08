"""
Character card data models.

This module provides Pydantic models for loading, validating, and working with
character cards in both V1 (legacy) and V2 formats. Character cards contain all
the information needed to define an AI character's personality, appearance, and
behavior.

Classes:
    WorldInfoEntry: A single lorebook/world info entry
    CharacterBook: Collection of world info entries embedded in a character
    CharacterData: The main character information (name, personality, etc.)
    CharacterCard: Complete V2 character card with metadata
"""

from typing import Optional, Any
from pydantic import BaseModel, Field


class WorldInfoEntry(BaseModel):
    """
    A single world info/lorebook entry.

    World info entries are triggered by keywords in the conversation and inject
    additional context into the prompt. They're used to provide information about
    locations, objects, relationships, or events that should only be included when
    relevant.

    Attributes:
        keys: List of keywords/regex patterns that trigger this entry.
              Regex format: "/pattern/flags" (e.g., "/magic|spell/i")
        content: Text to inject into the prompt when triggered
        enabled: Whether this entry is currently active
        insertion_order: Priority for injection order (higher = later). Range: 0-999
        extensions: App-specific metadata (preserved when loading/saving)
        case_sensitive: Whether keyword matching is case-sensitive (default: False)
        name: Display name for this entry (UI only, not sent to AI)
        priority: Discard priority when token budget is exceeded (higher = kept)
        constant: If True, always inject regardless of keyword match
        selective: If True, requires secondary_keys to also match
        secondary_keys: Additional keywords required when selective=True
        position: Where to inject relative to character description

    Example:
        >>> entry = WorldInfoEntry(
        ...     keys=["tower", "mage's tower"],
        ...     content="The Mage's Tower is an ancient structure...",
        ...     enabled=True,
        ...     insertion_order=100,
        ...     extensions={}
        ... )
        >>> "tower" in entry.keys
        True
    """

    # Required fields
    keys: list[str] = Field(
        description="Keywords or regex patterns that trigger this entry"
    )
    content: str = Field(
        description="Text to inject when entry is triggered"
    )
    enabled: bool = Field(
        description="Whether this entry is active"
    )
    insertion_order: int = Field(
        description="Priority for injection order (higher = later, range 0-999)"
    )
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="App-specific metadata"
    )

    # Optional fields
    case_sensitive: bool = Field(
        default=False,
        description="Whether keyword matching is case-sensitive"
    )
    name: Optional[str] = Field(
        default=None,
        description="Display name for UI (not sent to AI)"
    )
    priority: Optional[int] = Field(
        default=None,
        description="Discard priority when over token budget (higher = kept)"
    )
    constant: bool = Field(
        default=False,
        description="Always inject regardless of keywords"
    )
    selective: bool = Field(
        default=False,
        description="Require secondary_keys to also match"
    )
    secondary_keys: list[str] = Field(
        default_factory=list,
        description="Additional required keywords when selective=True"
    )
    position: Optional[str] = Field(
        default=None,
        description="Injection position: 'before_char' or 'after_char'"
    )


class CharacterBook(BaseModel):
    """
    Collection of world info entries embedded in a character card.

    The character book (also called lorebook) contains context that should be
    dynamically injected into prompts based on keywords in the conversation.
    This allows characters to carry their own world-building information.

    Attributes:
        entries: List of world info entries
        name: Optional name for this lorebook
        description: Optional description of the lorebook's purpose
        scan_depth: How many recent messages to scan for keywords (default: 10)
        token_budget: Maximum tokens to spend on lorebook entries (default: 1024)
        recursive_scanning: Whether to scan activated entries for more keywords
        extensions: App-specific metadata

    Example:
        >>> book = CharacterBook(
        ...     entries=[entry1, entry2],
        ...     scan_depth=10,
        ...     token_budget=1024,
        ...     extensions={}
        ... )
        >>> len(book.entries)
        2
    """

    entries: list[WorldInfoEntry] = Field(
        description="List of world info entries"
    )
    name: Optional[str] = Field(
        default=None,
        description="Name of this lorebook"
    )
    description: Optional[str] = Field(
        default=None,
        description="Description of lorebook's purpose"
    )
    scan_depth: int = Field(
        default=10,
        description="Number of recent messages to scan for keywords"
    )
    token_budget: int = Field(
        default=1024,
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


class CharacterData(BaseModel):
    """
    Main character information and personality definition.

    This class contains all the information that defines a character's personality,
    appearance, and behavior. It supports both V1 (legacy) and V2 formats, with
    V2 adding additional optional fields for more control.

    V1 FIELDS (required for backward compatibility):
        name: Character's display name (e.g., "Alice the Wizard")
        description: Physical appearance and background (sent to AI)
        personality: Personality traits and mannerisms (sent to AI)
        scenario: Context/setting of the interaction (sent to AI)
        first_mes: Opening greeting message (shown to user)
        mes_example: Example dialogue showing conversation format (sent to AI)

    V2 FIELDS (optional enhancements):
        creator_notes: Notes for users (NOT sent to AI, UI display only)
        system_prompt: Override for system prompt (use {{original}} to include default)
        post_history_instructions: Instructions after chat history (replaces "jailbreak")
        alternate_greetings: Additional first message options
        tags: Categories for filtering (not sent to AI)
        creator: Creator's name or handle
        character_version: Version string for tracking updates
        extensions: App-specific metadata (preserved across saves)
        character_book: Embedded lorebook entries

    Example:
        >>> data = CharacterData(
        ...     name="Alice",
        ...     description="A wise wizard with silver hair...",
        ...     personality="Patient, curious, enjoys wordplay",
        ...     scenario="In the grand library of the Mage's Tower",
        ...     first_mes="Hello! Welcome to my library.",
        ...     mes_example="{{user}}: Hi!\\n{{char}}: Greetings!",
        ...     tags=["fantasy", "magic", "teacher"]
        ... )
        >>> data.name
        'Alice'
    """

    # V1 Required Fields - must be present for all character cards
    name: str = Field(
        description="Character's display name"
    )
    description: str = Field(
        description="Physical appearance and background (included in prompt)"
    )
    personality: str = Field(
        description="Personality traits and speech patterns (included in prompt)"
    )
    scenario: str = Field(
        description="Context and setting of the interaction (included in prompt)"
    )
    first_mes: str = Field(
        description="Initial greeting message shown to user"
    )
    mes_example: str = Field(
        description="Example dialogue demonstrating conversation format"
    )

    # V2 Optional Fields - enhance character definition
    creator_notes: str = Field(
        default="",
        description="User-facing notes NOT sent to AI (usage tips, background)"
    )
    system_prompt: str = Field(
        default="",
        description="Override system prompt (use {{original}} to include default)"
    )
    post_history_instructions: str = Field(
        default="",
        description="Instructions injected after chat history (format, tone guidance)"
    )
    alternate_greetings: list[str] = Field(
        default_factory=list,
        description="Additional first message options for variety"
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Categories for filtering/organization (not sent to AI)"
    )
    creator: str = Field(
        default="",
        description="Creator's name or handle for attribution"
    )
    character_version: str = Field(
        default="",
        description="Version string for tracking updates (e.g., '1.2.3' or '2024-01-15')"
    )
    extensions: dict[str, Any] = Field(
        default_factory=dict,
        description="App-specific metadata preserved across saves"
    )
    character_book: Optional[CharacterBook] = Field(
        default=None,
        description="Embedded lorebook entries for dynamic context injection"
    )


class CharacterCard(BaseModel):
    """
    Complete V2 character card with format identification.

    This is the top-level structure for a character card. It wraps the character
    data with version identification fields to ensure compatibility. Character cards
    are stored as PNG files with this JSON structure embedded in the 'chara' EXIF
    field (base64-encoded).

    The spec fields allow different applications to recognize and validate the
    format. V1 cards (legacy format without spec field) are automatically converted
    to V2 when loaded.

    Attributes:
        spec: Format identifier (always "chara_card_v2")
        spec_version: Version number (always "2.0")
        data: The actual character information

    Example:
        >>> card = CharacterCard(
        ...     spec="chara_card_v2",
        ...     spec_version="2.0",
        ...     data=CharacterData(
        ...         name="Alice",
        ...         description="A wise wizard...",
        ...         personality="Patient and curious",
        ...         scenario="In a magical library",
        ...         first_mes="Hello!",
        ...         mes_example="Example dialogue"
        ...     )
        ... )
        >>> card.spec
        'chara_card_v2'
        >>> card.data.name
        'Alice'
    """

    spec: str = Field(
        default="chara_card_v2",
        description="Format identifier for character card specification"
    )
    spec_version: str = Field(
        default="2.0",
        description="Version number of the specification"
    )
    data: CharacterData = Field(
        description="The actual character information and personality"
    )

    def get_first_message(self, greeting_index: int = 0) -> str:
        """
        Get a first message for starting a new chat.

        Returns either the default first message or one of the alternate greetings
        based on the provided index. If the index is out of range, returns the
        default first message.

        Args:
            greeting_index: Index of the greeting to use. 0 = default first_mes,
                          1+ = alternate_greetings[index-1]

        Returns:
            The selected first message string

        Example:
            >>> card.get_first_message(0)
            "Hello! How are you?"
            >>> card.get_first_message(1)
            "Greetings, traveler!"
        """
        # Index 0 is always the default first message
        if greeting_index == 0:
            return self.data.first_mes

        # Index 1+ maps to alternate_greetings
        alt_index = greeting_index - 1

        # Check if the alternate greeting exists
        if alt_index < len(self.data.alternate_greetings):
            return self.data.alternate_greetings[alt_index]

        # Fall back to default if index is out of range
        return self.data.first_mes

    def count_greetings(self) -> int:
        """
        Count total number of available greeting messages.

        Returns the total number of greetings including the default first_mes
        plus all alternate greetings.

        Returns:
            Total number of available greetings (minimum 1)

        Example:
            >>> card.count_greetings()
            3  # 1 default + 2 alternates
        """
        # Always have at least the default first_mes
        return 1 + len(self.data.alternate_greetings)

    def has_lorebook(self) -> bool:
        """
        Check if this character has an embedded lorebook.

        Returns:
            True if character has a character_book with entries, False otherwise

        Example:
            >>> card.has_lorebook()
            True
        """
        return (
            self.data.character_book is not None
            and len(self.data.character_book.entries) > 0
        )


def convert_v1_to_v2(v1_data: dict[str, Any]) -> dict[str, Any]:
    """
    Convert a V1 character card to V2 format.

    V1 cards don't have a 'spec' field and only contain the basic character
    information. This function takes a V1 card dictionary and adds all the V2
    fields with appropriate defaults, making it compatible with the V2 specification.

    Args:
        v1_data: Dictionary containing V1 character data with fields like
                name, description, personality, etc.

    Returns:
        Dictionary with V2 structure including all required and optional fields

    Example:
        >>> v1 = {
        ...     "name": "Alice",
        ...     "description": "A wizard",
        ...     "personality": "Wise",
        ...     "scenario": "In a library",
        ...     "first_mes": "Hello!",
        ...     "mes_example": "Example"
        ... }
        >>> v2 = convert_v1_to_v2(v1)
        >>> v2['creator_notes']
        ''
        >>> v2['alternate_greetings']
        []
    """
    return {
        # Copy all V1 fields (use .get() with defaults to handle missing fields)
        "name": v1_data.get("name", ""),
        "description": v1_data.get("description", ""),
        "personality": v1_data.get("personality", ""),
        "scenario": v1_data.get("scenario", ""),
        "first_mes": v1_data.get("first_mes", ""),
        "mes_example": v1_data.get("mes_example", ""),

        # Add V2 fields with empty/default values
        "creator_notes": "",
        "system_prompt": "",
        "post_history_instructions": "",
        "alternate_greetings": [],
        "tags": [],
        "creator": "",
        "character_version": "",
        "extensions": {},
        "character_book": None,
    }
