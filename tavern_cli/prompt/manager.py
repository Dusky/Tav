"""
Prompt configuration manager.

This module provides the PromptManager class for loading, saving,
and manipulating prompt configurations.

Classes:
    PromptManager: Manages prompt configurations and presets
"""

import json
from pathlib import Path
from typing import Optional

from tavern_cli.models.prompt_config import PromptConfig, PromptPiece
from tavern_cli.prompt.pieces import (
    create_default_config,
    create_minimal_config,
    create_detailed_config,
    create_roleplay_config
)


class PromptManagerError(Exception):
    """Exception raised when prompt manager operations fail."""
    pass


class PromptManager:
    """
    Manager for prompt configurations.

    Handles loading, saving, and manipulating prompt configurations,
    including preset management.

    Attributes:
        config: Current PromptConfig instance
        config_path: Path to the configuration file

    Example:
        >>> manager = PromptManager()
        >>> manager.load_config()
        >>> manager.toggle_piece("Example Dialogue")
        >>> manager.save_config()
    """

    # Built-in presets
    PRESETS = {
        "default": create_default_config,
        "minimal": create_minimal_config,
        "detailed": create_detailed_config,
        "roleplay": create_roleplay_config,
    }

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize prompt manager.

        Args:
            config_path: Path to config file (default: ~/.tav/prompt_config.json)
        """
        if config_path is None:
            config_path = Path.home() / ".tav" / "prompt_config.json"

        self.config_path = config_path
        self.config: Optional[PromptConfig] = None

    def load_config(self) -> PromptConfig:
        """
        Load prompt configuration from file or create default.

        If the config file exists, loads it. Otherwise creates and
        saves a default configuration.

        Returns:
            Loaded or default PromptConfig

        Raises:
            PromptManagerError: If file cannot be read or parsed
        """
        if self.config_path.exists():
            try:
                with self.config_path.open('r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.config = PromptConfig.model_validate(data)
                    return self.config
            except Exception as e:
                raise PromptManagerError(
                    f"Failed to load prompt config from {self.config_path}: {e}"
                )
        else:
            # Create default config
            self.config = create_default_config()
            self.save_config()
            return self.config

    def save_config(self) -> None:
        """
        Save current configuration to file.

        Raises:
            PromptManagerError: If file cannot be written
        """
        if self.config is None:
            raise PromptManagerError("No configuration to save")

        try:
            # Ensure directory exists
            self.config_path.parent.mkdir(parents=True, exist_ok=True)

            # Save as JSON with pretty formatting
            with self.config_path.open('w', encoding='utf-8') as f:
                data = self.config.model_dump(mode='json')
                json.dump(data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            raise PromptManagerError(
                f"Failed to save prompt config to {self.config_path}: {e}"
            )

    def get_enabled_pieces(self) -> list[PromptPiece]:
        """
        Get all enabled pieces sorted for assembly.

        Returns:
            List of enabled PromptPiece instances
        """
        if self.config is None:
            self.load_config()

        return self.config.get_enabled_pieces()

    def add_piece(self, piece: PromptPiece) -> None:
        """
        Add a new prompt piece.

        Args:
            piece: PromptPiece to add
        """
        if self.config is None:
            self.load_config()

        self.config.pieces.append(piece)

    def remove_piece(self, name: str) -> bool:
        """
        Remove a prompt piece by name.

        Cannot remove system pieces.

        Args:
            name: Name of piece to remove

        Returns:
            True if removed, False if not found or is system piece
        """
        if self.config is None:
            self.load_config()

        for i, piece in enumerate(self.config.pieces):
            if piece.name == name:
                if piece.system_piece:
                    return False  # Cannot delete system pieces
                self.config.pieces.pop(i)
                return True

        return False

    def toggle_piece(self, name: str) -> bool:
        """
        Toggle a piece's enabled state.

        Args:
            name: Name of piece to toggle

        Returns:
            True if toggled, False if not found
        """
        if self.config is None:
            self.load_config()

        return self.config.toggle_piece(name)

    def reorder_piece(self, name: str, new_priority: int) -> bool:
        """
        Change a piece's priority (reorder within injection depth).

        Args:
            name: Name of piece to reorder
            new_priority: New priority value (higher = earlier)

        Returns:
            True if reordered, False if not found
        """
        if self.config is None:
            self.load_config()

        piece = self.config.get_piece_by_name(name)
        if piece:
            piece.priority = new_priority
            return True

        return False

    def load_preset(self, preset_name: str) -> PromptConfig:
        """
        Load a built-in preset configuration.

        Args:
            preset_name: Name of preset ("default", "minimal", "detailed", "roleplay")

        Returns:
            PromptConfig from preset

        Raises:
            PromptManagerError: If preset not found
        """
        preset_name = preset_name.lower()

        if preset_name not in self.PRESETS:
            available = ", ".join(self.PRESETS.keys())
            raise PromptManagerError(
                f"Unknown preset '{preset_name}'. Available: {available}"
            )

        self.config = self.PRESETS[preset_name]()
        return self.config

    def list_presets(self) -> list[str]:
        """
        List available preset names.

        Returns:
            List of preset names
        """
        return list(self.PRESETS.keys())

    def get_piece(self, name: str) -> Optional[PromptPiece]:
        """
        Get a piece by name.

        Args:
            name: Name of piece

        Returns:
            PromptPiece if found, None otherwise
        """
        if self.config is None:
            self.load_config()

        return self.config.get_piece_by_name(name)

    def update_piece_content(self, name: str, new_content: str) -> bool:
        """
        Update a piece's content.

        Args:
            name: Name of piece
            new_content: New content template

        Returns:
            True if updated, False if not found
        """
        piece = self.get_piece(name)
        if piece:
            piece.content = new_content
            return True

        return False
