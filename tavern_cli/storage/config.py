"""
Application settings management.

This module handles loading and saving application configuration from YAML files.
Settings include API keys, model selection, generation parameters, and app preferences.

Classes:
    APISettings: API provider configuration
    GenerationSettings: Model generation parameters
    ContextSettings: Context window and lorebook settings
    AppSettings: Main application settings
    LorebookSettings: Lorebook matching behavior

Functions:
    load_settings: Load settings from YAML file
    save_settings: Save settings to YAML file
    get_default_settings: Create default settings instance
"""

import os
from pathlib import Path
from typing import Optional
import yaml
from pydantic import BaseModel, Field


class APISettings(BaseModel):
    """
    API provider configuration.

    Attributes:
        provider: Which API provider to use
        openai_key: OpenAI API key (or empty to use env var)
        anthropic_key: Anthropic API key (or empty to use env var)
        google_key: Google API key (or empty to use env var)
        deepseek_key: DeepSeek API key (or empty to use env var)
        compatible_endpoint: Custom endpoint for compatible mode
        compatible_key: API key for compatible mode (optional)
        model: Model identifier (e.g., "gpt-4-turbo-preview")
        endpoint: API endpoint URL (for OpenAI, backward compatibility)

    Example:
        >>> api = APISettings(
        ...     provider="openai",
        ...     model="gpt-4-turbo-preview"
        ... )
    """

    provider: str = Field(
        default="openai",
        description="API provider to use: openai | anthropic | google | deepseek | compatible"
    )
    openai_key: str = Field(
        default="",
        description="OpenAI API key (leave empty to use OPENAI_API_KEY env var)"
    )
    anthropic_key: str = Field(
        default="",
        description="Anthropic API key (leave empty to use ANTHROPIC_API_KEY env var)"
    )
    google_key: str = Field(
        default="",
        description="Google API key (leave empty to use GOOGLE_API_KEY env var)"
    )
    deepseek_key: str = Field(
        default="",
        description="DeepSeek API key (leave empty to use DEEPSEEK_API_KEY env var)"
    )
    compatible_endpoint: str = Field(
        default="",
        description="Custom endpoint for compatible mode (e.g., http://localhost:8000/v1)"
    )
    compatible_key: str = Field(
        default="",
        description="API key for compatible mode (optional, many local servers don't need it)"
    )
    model: str = Field(
        default="gpt-4-turbo-preview",
        description="Model identifier to use for generation"
    )
    endpoint: str = Field(
        default="https://api.openai.com/v1",
        description="API endpoint URL (for OpenAI, backward compatibility)"
    )

    def get_api_key(self) -> Optional[str]:
        """
        Get the API key for the current provider.

        Checks the provider-specific key field first, then falls back to
        environment variables.

        Returns:
            API key string, or None if not configured

        Example:
            >>> settings.api.get_api_key()
            'sk-...'
        """
        if self.provider == "openai":
            return self.openai_key or os.environ.get("OPENAI_API_KEY")
        elif self.provider == "anthropic":
            return self.anthropic_key or os.environ.get("ANTHROPIC_API_KEY")
        elif self.provider == "google":
            return self.google_key or os.environ.get("GOOGLE_API_KEY")
        elif self.provider == "deepseek":
            return self.deepseek_key or os.environ.get("DEEPSEEK_API_KEY")
        elif self.provider == "compatible":
            return self.compatible_key or None
        return None


class GenerationSettings(BaseModel):
    """
    Model generation parameters.

    These control how the AI generates responses.

    Attributes:
        temperature: Randomness (0.0-2.0, higher = more creative)
        max_tokens: Maximum tokens to generate per response
        top_p: Nucleus sampling parameter (0.0-1.0)
        top_k: Top-K sampling (0=disabled, limits vocabulary)
        frequency_penalty: Penalize repeating tokens (-2.0 to 2.0)
        presence_penalty: Penalize tokens based on presence (-2.0 to 2.0)

    Example:
        >>> gen = GenerationSettings(temperature=0.9, max_tokens=500)
    """

    temperature: float = Field(
        default=0.9,
        ge=0.0,
        le=2.0,
        description="Sampling temperature (0.0-2.0, higher = more creative)"
    )
    max_tokens: int = Field(
        default=500,
        gt=0,
        description="Maximum tokens to generate per response"
    )
    top_p: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Nucleus sampling parameter (0.0-1.0)"
    )
    top_k: int = Field(
        default=0,
        ge=0,
        description="Top-K sampling (0=disabled, limits vocabulary size)"
    )
    frequency_penalty: float = Field(
        default=0.0,
        ge=-2.0,
        le=2.0,
        description="Frequency penalty (-2.0 to 2.0)"
    )
    presence_penalty: float = Field(
        default=0.0,
        ge=-2.0,
        le=2.0,
        description="Presence penalty (-2.0 to 2.0)"
    )


class ContextSettings(BaseModel):
    """
    Context window and lorebook configuration.

    Controls how much context is sent to the AI and how lorebook
    entries are selected.

    Attributes:
        max_context: Maximum context window size in tokens
        lorebook_budget: Maximum tokens for lorebook entries
        scan_depth: Number of recent messages to scan for keywords
        use_example_messages: Include character's example messages in context

    Example:
        >>> ctx = ContextSettings(max_context=8192, lorebook_budget=2048)
    """

    max_context: int = Field(
        default=8192,
        gt=0,
        description="Maximum context window size in tokens"
    )
    lorebook_budget: int = Field(
        default=2048,
        gt=0,
        description="Maximum tokens for lorebook entries"
    )
    scan_depth: int = Field(
        default=10,
        gt=0,
        description="Number of recent messages to scan for keywords"
    )
    use_example_messages: bool = Field(
        default=True,
        description="Include character's example messages in context"
    )


class LorebookSettings(BaseModel):
    """
    Lorebook matching behavior.

    Controls how keywords are matched in conversations.

    Attributes:
        enabled: Whether the lorebook system is active
        case_sensitive: Use case-sensitive keyword matching
        match_whole_words: Only match whole words (not substrings)
        recursive_scanning: Scan activated entries for more keywords
        max_recursion_depth: Maximum depth for recursive scanning

    Example:
        >>> lore = LorebookSettings(enabled=True, case_sensitive=False)
    """

    enabled: bool = Field(
        default=True,
        description="Enable the lorebook/world info system"
    )
    case_sensitive: bool = Field(
        default=False,
        description="Use case-sensitive keyword matching"
    )
    match_whole_words: bool = Field(
        default=True,
        description="Match whole words only (disable for non-English)"
    )
    recursive_scanning: bool = Field(
        default=False,
        description="Scan activated entries for additional keywords"
    )
    max_recursion_depth: int = Field(
        default=3,
        ge=1,
        description="Maximum recursion depth when recursive_scanning enabled"
    )


class AppSettings(BaseModel):
    """
    Main application settings.

    This is the root settings object that contains all configuration.

    Attributes:
        api: API provider settings
        generation: Model generation parameters
        context: Context window and lorebook settings
        lorebook: Lorebook matching settings
        data_directory: Where to store characters, chats, etc.
        user_name: User's display name in chats
        theme: UI theme name (e.g., "textual-dark", "gruvbox", "nord", "dracula")
        debug: Enable debug logging
        autosave_interval: Seconds between autosaves (0 = after each message)

    Example:
        >>> settings = AppSettings()
        >>> settings.api.provider
        'openai'
    """

    api: APISettings = Field(
        default_factory=APISettings,
        description="API provider configuration"
    )
    generation: GenerationSettings = Field(
        default_factory=GenerationSettings,
        description="Model generation parameters"
    )
    context: ContextSettings = Field(
        default_factory=ContextSettings,
        description="Context window and lorebook configuration"
    )
    lorebook: LorebookSettings = Field(
        default_factory=LorebookSettings,
        description="Lorebook matching behavior"
    )
    data_directory: str = Field(
        default="~/.tav",
        description="Root directory for data storage"
    )
    user_name: str = Field(
        default="You",
        description="User's display name in chats"
    )
    theme: str = Field(
        default="textual-dark",
        description="UI theme name (e.g., textual-dark, gruvbox, nord, dracula). See /themes for all available themes."
    )
    debug: bool = Field(
        default=False,
        description="Enable debug logging"
    )
    autosave_interval: int = Field(
        default=0,
        ge=0,
        description="Autosave interval in seconds (0 = after each message)"
    )

    def get_data_path(self) -> Path:
        """
        Get the data directory as an expanded Path object.

        Expands ~ and environment variables in the path.

        Returns:
            Absolute path to the data directory

        Example:
            >>> settings.get_data_path()
            PosixPath('/home/user/.tav')
        """
        return Path(self.data_directory).expanduser().resolve()


def get_settings_path(data_directory: Optional[Path] = None) -> Path:
    """
    Get the path to the settings YAML file.

    Args:
        data_directory: Optional override for data directory.
                       If None, uses ~/.tav

    Returns:
        Path to settings.yaml

    Example:
        >>> path = get_settings_path()
        >>> print(path)
        PosixPath('/home/user/.tav/settings.yaml')
    """
    if data_directory is None:
        data_directory = Path("~/.tav").expanduser()

    return data_directory / "settings.yaml"


def load_settings(config_path: Optional[Path] = None) -> AppSettings:
    """
    Load settings from a YAML file.

    Loads application settings from the specified YAML file. If the file
    doesn't exist, returns default settings. If the file exists but has
    missing fields, they're filled with defaults.

    Args:
        config_path: Path to settings YAML file. If None, uses ~/.tav/settings.yaml

    Returns:
        AppSettings instance with loaded or default values

    Example:
        >>> settings = load_settings()
        >>> print(settings.api.model)
        'gpt-4-turbo-preview'
    """
    # Determine settings file path
    if config_path is None:
        config_path = get_settings_path()

    # If file doesn't exist, return defaults
    if not config_path.exists():
        return AppSettings()

    try:
        # Load YAML file
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)

        # If file is empty, return defaults
        if config_data is None:
            return AppSettings()

        # Validate with Pydantic (fills in missing fields with defaults)
        return AppSettings.model_validate(config_data)

    except Exception as e:
        # If loading fails, return defaults
        # In a production app, you might want to log this error
        print(f"Warning: Failed to load settings from {config_path}: {e}")
        print("Using default settings instead.")
        return AppSettings()


def save_settings(settings: AppSettings, config_path: Optional[Path] = None) -> None:
    """
    Save settings to a YAML file.

    Writes the settings to a YAML file with nice formatting and comments.

    Args:
        settings: AppSettings instance to save
        config_path: Path to settings YAML file. If None, uses ~/.tav/settings.yaml

    Raises:
        OSError: If file cannot be written

    Example:
        >>> settings = AppSettings()
        >>> settings.api.model = "gpt-4"
        >>> save_settings(settings)
    """
    # Determine settings file path
    if config_path is None:
        config_path = get_settings_path()

    # Create parent directory if needed
    config_path.parent.mkdir(parents=True, exist_ok=True)

    # Convert to dictionary
    config_data = settings.model_dump(exclude_none=False)

    # Write YAML file with nice formatting
    with open(config_path, 'w', encoding='utf-8') as f:
        # Add header comment
        f.write("# Tav Configuration File\n")
        f.write("# This file is automatically generated and updated by Tav\n\n")

        # Write YAML
        yaml.dump(
            config_data,
            f,
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True
        )


def get_default_settings() -> AppSettings:
    """
    Create a new AppSettings instance with default values.

    Returns:
        AppSettings with all default values

    Example:
        >>> settings = get_default_settings()
        >>> settings.api.provider
        'openai'
    """
    return AppSettings()
