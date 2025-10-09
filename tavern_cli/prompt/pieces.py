"""
Default prompt pieces and preset configurations.

This module provides factory functions for creating standard prompt
configurations with sensible defaults.

Functions:
    create_default_config: Create default prompt configuration
    create_minimal_config: Create minimal prompt configuration
    create_detailed_config: Create detailed prompt configuration
"""

from tavern_cli.models.prompt_config import (
    PromptConfig,
    PromptPiece,
    PromptRole,
    InjectionDepth
)


def create_default_config() -> PromptConfig:
    """
    Create the default prompt configuration.

    Returns a prompt config with standard pieces for character roleplay,
    including character description, personality, scenario, examples,
    and post-history instructions.

    Returns:
        PromptConfig with default pieces

    Example:
        >>> config = create_default_config()
        >>> len(config.pieces)
        8
    """
    pieces = [
        # 1. Main System Prompt (START)
        PromptPiece(
            name="Main Instructions",
            content="Write {{char}}'s next reply in a fictional roleplay between {{char}} and {{user}}.",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.START,
            priority=100,
            system_piece=True
        ),

        # 2. Character Description (BEFORE_CHAR / AFTER_CHAR)
        PromptPiece(
            name="Character Description",
            content="{{description}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.AFTER_CHAR,
            priority=100,
            system_piece=True
        ),

        # 3. Character Personality
        PromptPiece(
            name="Character Personality",
            content="{{char}}'s personality: {{personality}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.AFTER_CHAR,
            priority=90,
            system_piece=True
        ),

        # 4. Scenario
        PromptPiece(
            name="Scenario",
            content="Scenario: {{scenario}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.AFTER_CHAR,
            priority=80,
            system_piece=True
        ),

        # 5. Example Dialogue
        PromptPiece(
            name="Example Dialogue",
            content="{{mes_example}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.AFTER_CHAR,
            priority=70,
            system_piece=True
        ),

        # 6. System Prompt Override (if character has one)
        PromptPiece(
            name="System Prompt",
            content="{{system_prompt}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.START,
            priority=90,
            system_piece=True
        ),

        # 7. Post-History Instructions
        PromptPiece(
            name="Post-History Instructions",
            content="{{post_history_instructions}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.END,
            priority=100,
            system_piece=True
        ),

        # 8. World Info placeholder (injected before chat)
        PromptPiece(
            name="World Info",
            content="{{world_info}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.BEFORE_CHAT,
            priority=100,
            system_piece=True
        ),
    ]

    return PromptConfig(
        pieces=pieces,
        macro_expansion_enabled=True,
        token_budget=0  # No limit by default
    )


def create_minimal_config() -> PromptConfig:
    """
    Create a minimal prompt configuration.

    Only includes essential pieces: main instructions, description,
    and chat history. Good for testing or when context is limited.

    Returns:
        PromptConfig with minimal pieces
    """
    pieces = [
        PromptPiece(
            name="Main Instructions",
            content="Continue the roleplay as {{char}}.",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.START,
            priority=100,
            system_piece=True
        ),
        PromptPiece(
            name="Character Description",
            content="{{description}}",
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.AFTER_CHAR,
            priority=100,
            system_piece=True
        ),
    ]

    return PromptConfig(
        pieces=pieces,
        macro_expansion_enabled=True,
        token_budget=0
    )


def create_detailed_config() -> PromptConfig:
    """
    Create a detailed prompt configuration.

    Includes all standard pieces plus additional formatting instructions
    and guidance. Good for ensuring consistent, high-quality outputs.

    Returns:
        PromptConfig with detailed pieces
    """
    config = create_default_config()

    # Add extra formatting piece
    config.pieces.append(
        PromptPiece(
            name="Formatting Guidelines",
            content=(
                "Guidelines:\n"
                "- Write detailed, vivid descriptions\n"
                "- Stay in character at all times\n"
                "- Use italics for actions: *like this*\n"
                "- Avoid repetition and purple prose"
            ),
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.END,
            priority=90,
            system_piece=False  # User can delete this one
        )
    )

    return config


def create_roleplay_config() -> PromptConfig:
    """
    Create a roleplay-focused prompt configuration.

    Emphasizes character consistency and immersive storytelling.

    Returns:
        PromptConfig optimized for roleplay
    """
    config = create_default_config()

    # Add roleplay-specific guidance
    config.pieces.append(
        PromptPiece(
            name="Roleplay Guidelines",
            content=(
                "Roleplay focus:\n"
                "- Maintain character voice and mannerisms\n"
                "- Respond to {{user}}'s actions and dialogue naturally\n"
                "- Describe sensory details and emotions\n"
                "- Keep responses between 2-4 paragraphs"
            ),
            enabled=True,
            role=PromptRole.SYSTEM,
            injection_depth=InjectionDepth.END,
            priority=80,
            system_piece=False
        )
    )

    return config
