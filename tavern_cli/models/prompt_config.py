"""
Prompt configuration data models.

This module provides models for configuring how prompts are assembled,
allowing granular control over which pieces are included and in what order.

Classes:
    PromptRole: Enum for message roles (system, user, assistant)
    InjectionDepth: Enum for where prompt pieces are injected
    PromptPiece: Individual configurable prompt component
    PromptConfig: Complete prompt configuration with pieces
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class PromptRole(str, Enum):
    """
    Message role for prompt pieces.

    Determines how the piece is formatted in the final prompt.
    """
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class InjectionDepth(str, Enum):
    """
    Where a prompt piece is injected in the final prompt.

    Defines the insertion point relative to other prompt components.
    """
    START = "start"  # Very beginning (main system prompt)
    BEFORE_CHAR = "before_char"  # Before character info
    AFTER_CHAR = "after_char"  # After character info, before examples
    BEFORE_CHAT = "before_chat"  # Before chat history
    AFTER_CHAT = "after_chat"  # After chat history
    END = "end"  # Very end (post-history instructions)


class PromptPiece(BaseModel):
    """
    Individual configurable prompt component.

    Represents a single piece of the prompt that can be toggled,
    reordered, and customized.

    Attributes:
        name: Display name for this piece
        content: Template content (supports {{char}}, {{user}} macros)
        enabled: Whether this piece is included in the prompt
        role: Message role (system/user/assistant)
        injection_depth: Where in the prompt this piece goes
        priority: Sort order within the same injection depth (higher = earlier)
        system_piece: If True, cannot be deleted (only disabled)

    Example:
        >>> piece = PromptPiece(
        ...     name="Character Personality",
        ...     content="{{char}} is {{personality}}",
        ...     enabled=True,
        ...     role=PromptRole.SYSTEM,
        ...     injection_depth=InjectionDepth.AFTER_CHAR,
        ...     priority=90
        ... )
    """
    name: str = Field(..., description="Display name for this prompt piece")
    content: str = Field(default="", description="Template content with macro support")
    enabled: bool = Field(default=True, description="Whether this piece is active")
    role: PromptRole = Field(default=PromptRole.SYSTEM, description="Message role")
    injection_depth: InjectionDepth = Field(
        default=InjectionDepth.START,
        description="Where this piece is injected"
    )
    priority: int = Field(
        default=50,
        description="Sort order within injection depth (higher = earlier)"
    )
    system_piece: bool = Field(
        default=False,
        description="System piece (cannot be deleted)"
    )


class PromptConfig(BaseModel):
    """
    Complete prompt configuration.

    Contains all prompt pieces and configuration for how the prompt
    is assembled from character data and chat history.

    Attributes:
        pieces: List of all prompt pieces
        macro_expansion_enabled: Whether to expand {{char}}, {{user}} macros
        token_budget: Maximum tokens for assembled prompt (0 = no limit)

    Example:
        >>> config = PromptConfig(
        ...     pieces=[piece1, piece2, piece3],
        ...     macro_expansion_enabled=True,
        ...     token_budget=4000
        ... )
    """
    pieces: list[PromptPiece] = Field(
        default_factory=list,
        description="All prompt pieces"
    )
    macro_expansion_enabled: bool = Field(
        default=True,
        description="Enable {{char}}, {{user}} macro expansion"
    )
    token_budget: int = Field(
        default=0,
        description="Max tokens for prompt (0 = no limit)"
    )

    def get_enabled_pieces(self) -> list[PromptPiece]:
        """
        Get all enabled pieces sorted by injection depth and priority.

        Returns:
            List of enabled PromptPiece instances, sorted for assembly
        """
        enabled = [p for p in self.pieces if p.enabled]

        # Sort by injection depth order, then priority (higher first)
        depth_order = {
            InjectionDepth.START: 0,
            InjectionDepth.BEFORE_CHAR: 1,
            InjectionDepth.AFTER_CHAR: 2,
            InjectionDepth.BEFORE_CHAT: 3,
            InjectionDepth.AFTER_CHAT: 4,
            InjectionDepth.END: 5,
        }

        return sorted(
            enabled,
            key=lambda p: (depth_order[p.injection_depth], -p.priority)
        )

    def get_piece_by_name(self, name: str) -> Optional[PromptPiece]:
        """
        Find a piece by name.

        Args:
            name: Name of the piece to find

        Returns:
            PromptPiece if found, None otherwise
        """
        for piece in self.pieces:
            if piece.name == name:
                return piece
        return None

    def toggle_piece(self, name: str) -> bool:
        """
        Toggle a piece's enabled state.

        Args:
            name: Name of the piece to toggle

        Returns:
            True if toggled, False if not found
        """
        piece = self.get_piece_by_name(name)
        if piece:
            piece.enabled = not piece.enabled
            return True
        return False
