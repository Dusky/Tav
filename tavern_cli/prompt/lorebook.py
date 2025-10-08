"""
Lorebook entry matching and activation logic.

This module handles scanning conversation text for keywords, matching them
against lorebook entries, and determining which entries should be injected
into the prompt based on priorities and token budgets.

Functions:
    match_entries: Find entries triggered by scan text
    compile_regex_key: Compile a regex pattern from key string
    check_key_match: Check if a key matches the scan text
    sort_entries_by_priority: Sort entries for insertion
"""

import re
from typing import Optional
from tavern_cli.models.lorebook import WorldInfoEntry
from tavern_cli.utils.tokenizers import count_tokens


def compile_regex_key(key: str) -> Optional[re.Pattern]:
    """
    Compile a regex pattern from a key string.

    Detects regex format: /pattern/flags
    Flags supported: i (case-insensitive), m (multiline), s (dotall)

    Args:
        key: Key string, either plain text or /pattern/flags format

    Returns:
        Compiled regex Pattern if key is regex format, None otherwise

    Example:
        >>> pattern = compile_regex_key("/\\bwizard\\b/i")
        >>> pattern.search("The Wizard appeared")
        <Match object>
    """
    # Check if key is in regex format: /pattern/flags
    if not key.startswith('/'):
        return None

    # Find the closing /
    last_slash = key.rfind('/')
    if last_slash <= 0:
        return None

    # Extract pattern and flags
    pattern_str = key[1:last_slash]
    flags_str = key[last_slash + 1:] if last_slash < len(key) - 1 else ""

    # Parse flags
    flags = 0
    if 'i' in flags_str:
        flags |= re.IGNORECASE
    if 'm' in flags_str:
        flags |= re.MULTILINE
    if 's' in flags_str:
        flags |= re.DOTALL

    try:
        # Compile the regex
        return re.compile(pattern_str, flags)
    except re.error:
        # Invalid regex, return None
        return None


def check_key_match(
    key: str,
    scan_text: str,
    case_sensitive: bool = False
) -> bool:
    """
    Check if a key matches the scan text.

    Supports both plain text and regex keys. For plain text, performs
    substring matching (optionally case-sensitive).

    Args:
        key: Key to search for (plain text or /regex/flags)
        scan_text: Text to search in
        case_sensitive: Whether plain text matching is case-sensitive

    Returns:
        True if key matches, False otherwise

    Example:
        >>> check_key_match("wizard", "The wizard appeared", False)
        True
        >>> check_key_match("/\\bwizard\\b/i", "The Wizard", False)
        True
    """
    # Try as regex first
    regex = compile_regex_key(key)
    if regex:
        return regex.search(scan_text) is not None

    # Plain text matching
    if case_sensitive:
        return key in scan_text
    else:
        return key.lower() in scan_text.lower()


def match_entries(
    scan_text: str,
    entries: list[WorldInfoEntry],
    token_budget: int = 2048,
    model: str = "gpt-4"
) -> list[WorldInfoEntry]:
    """
    Find lorebook entries triggered by the scan text.

    Checks each entry's keys against the scan text. Handles:
    - Regex keys (/pattern/flags format)
    - Case-sensitive matching
    - Selective entries (require secondary_keys)
    - Constant entries (always included)
    - Token budget enforcement
    - Priority-based ordering

    Args:
        scan_text: Text to scan for keywords (usually recent messages)
        entries: List of WorldInfoEntry objects to check
        token_budget: Maximum tokens to allocate for lorebook
        model: Model name for token counting

    Returns:
        List of activated entries, sorted by insertion_order (ascending)

    Example:
        >>> activated = match_entries(
        ...     "The wizard cast a spell in the enchanted forest",
        ...     lorebook.entries,
        ...     token_budget=2048
        ... )
        >>> len(activated)
        2
    """
    activated_entries = []
    constant_entries = []

    # First pass: find all matching entries
    for entry in entries:
        # Skip disabled entries
        if not entry.enabled:
            continue

        # Constant entries are always included
        if entry.constant:
            constant_entries.append(entry)
            continue

        # Check if any primary key matches
        primary_match = False
        for key in entry.keys:
            if check_key_match(key, scan_text, entry.case_sensitive):
                primary_match = True
                break

        if not primary_match:
            continue

        # If selective, also check secondary keys
        if entry.selective and entry.secondary_keys:
            secondary_match = False
            for sec_key in entry.secondary_keys:
                if check_key_match(sec_key, scan_text, entry.case_sensitive):
                    secondary_match = True
                    break

            # Selective entry requires both primary and secondary match
            if not secondary_match:
                continue

        # Entry is activated
        activated_entries.append(entry)

    # Sort non-constant entries by priority (higher priority = kept if budget tight)
    # We'll apply budget from lowest to highest priority
    activated_entries.sort(
        key=lambda e: e.priority if e.priority is not None else 0,
        reverse=False  # Lowest priority first for budget culling
    )

    # Apply token budget to non-constant entries
    budgeted_entries = []
    tokens_used = 0

    for entry in activated_entries:
        # Count tokens in this entry's content
        entry_tokens = count_tokens(entry.content, model)

        # Check if adding this entry exceeds budget
        if tokens_used + entry_tokens <= token_budget:
            budgeted_entries.append(entry)
            tokens_used += entry_tokens
        # If over budget, skip this entry (lower priority entries culled first)

    # Combine constant entries (always included) with budgeted entries
    final_entries = constant_entries + budgeted_entries

    # Sort by insertion_order for final prompt construction
    # Higher insertion_order = inserted later in prompt (closer to user message)
    final_entries.sort(
        key=lambda e: e.insertion_order if e.insertion_order is not None else 0,
        reverse=False  # Ascending order
    )

    return final_entries


def build_scan_buffer(
    messages: list,
    scan_depth: int = 10,
    max_chars: int = 4000
) -> str:
    """
    Build a text buffer from recent messages for keyword scanning.

    Takes the last N messages and combines their text content into a single
    string for scanning. Limits total characters to prevent excessive memory use.

    Args:
        messages: List of Message objects
        scan_depth: Number of recent messages to include
        max_chars: Maximum total characters in buffer

    Returns:
        Combined text from recent messages

    Example:
        >>> scan_buffer = build_scan_buffer(messages, scan_depth=10)
        >>> activated = match_entries(scan_buffer, lorebook.entries)
    """
    # Get last N messages
    recent_messages = messages[-scan_depth:] if len(messages) > scan_depth else messages

    # Combine message text
    buffer_parts = []
    total_chars = 0

    for msg in recent_messages:
        # Get the message text (active swipe)
        text = msg.get_active_swipe() if hasattr(msg, 'get_active_swipe') else msg.mes

        # Check character limit
        if total_chars + len(text) > max_chars:
            # Add partial text up to limit
            remaining = max_chars - total_chars
            buffer_parts.append(text[:remaining])
            break

        buffer_parts.append(text)
        total_chars += len(text)

    # Join with spaces
    return " ".join(buffer_parts)


def format_lorebook_entries(entries: list[WorldInfoEntry]) -> str:
    """
    Format activated lorebook entries into a single text block.

    Combines multiple entries with clear separation for injection into prompt.

    Args:
        entries: List of activated WorldInfoEntry objects

    Returns:
        Formatted text block with all entries

    Example:
        >>> formatted = format_lorebook_entries(activated_entries)
        >>> print(formatted)
        '[Silverwood Forest: The Silverwood is an ancient...]\n\n[Crystal: ...]'
    """
    if not entries:
        return ""

    entry_blocks = []

    for entry in entries:
        # Use entry name if available, otherwise first key
        label = entry.name if entry.name else entry.keys[0] if entry.keys else "Entry"

        # Format as [Label: content]
        block = f"[{label}: {entry.content}]"
        entry_blocks.append(block)

    # Join with double newlines
    return "\n\n".join(entry_blocks)
