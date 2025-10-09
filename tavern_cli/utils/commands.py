"""
Slash command system for runtime configuration.

This module provides a command registry and built-in commands for
switching providers, models, and other settings during a chat session.

Classes:
    CommandRegistry: Registry for slash commands
    CommandContext: Context passed to command handlers

Functions:
    Built-in command handlers (cmd_provider, cmd_model, etc.)
"""

from dataclasses import dataclass
from typing import Callable, Optional, Any
from pathlib import Path
from datetime import datetime

from tavern_cli.api.factory import get_available_providers, create_provider
from tavern_cli.api.model_cache import get_global_cache
from tavern_cli.api.model_fetcher import ModelFetchError
from tavern_cli.storage.config import AppSettings, save_settings
from tavern_cli.storage.export import export_markdown, export_text, export_json, get_export_filename
from tavern_cli.utils.tokenizers import count_messages_tokens, estimate_token_limit
from tavern_cli.ui.themes import ThemeManager


@dataclass
class CommandContext:
    """
    Context passed to command handlers.

    Attributes:
        settings: Current application settings
        current_provider: Current API provider instance
        update_provider_callback: Callback to update provider
        update_status_callback: Callback to update status display
        messages: Current chat messages
        character: Current character
        metadata: Current chat metadata
        regenerate_callback: Callback to regenerate last message
        clear_chat_callback: Callback to clear current chat
    """
    settings: AppSettings
    current_provider: Any  # APIProvider, but avoid circular import
    update_provider_callback: Optional[Callable] = None
    update_status_callback: Optional[Callable] = None
    messages: Optional[list] = None
    character: Optional[Any] = None
    metadata: Optional[Any] = None
    regenerate_callback: Optional[Callable] = None
    clear_chat_callback: Optional[Callable] = None
    reload_theme_callback: Optional[Callable] = None
    show_model_selector_callback: Optional[Callable] = None


class CommandRegistry:
    """
    Registry for slash commands.

    This class manages the registration and execution of slash commands
    that can be typed in the chat interface.

    Example:
        >>> registry = CommandRegistry()
        >>> registry.register("help", cmd_help)
        >>> result = await registry.execute("/help", context)
    """

    def __init__(self):
        """Initialize command registry."""
        self.commands: dict[str, Callable] = {}
        self._register_builtin_commands()

    def _register_builtin_commands(self):
        """Register built-in commands."""
        self.commands["provider"] = cmd_provider
        self.commands["model"] = cmd_model
        self.commands["endpoint"] = cmd_endpoint
        self.commands["providers"] = cmd_providers
        self.commands["models"] = cmd_models
        self.commands["refresh-models"] = cmd_refresh_models
        self.commands["select-model"] = cmd_select_model
        self.commands["theme"] = cmd_theme
        self.commands["themes"] = cmd_themes
        self.commands["help"] = cmd_help
        self.commands["regen"] = cmd_regen
        self.commands["regenerate"] = cmd_regen  # Alias
        self.commands["export"] = cmd_export
        self.commands["stats"] = cmd_stats
        self.commands["clear"] = cmd_clear
        self.commands["retry"] = cmd_retry

    def register(self, name: str, handler: Callable):
        """
        Register a command handler.

        Args:
            name: Command name (without leading /)
            handler: Async function that takes (args: str, context: CommandContext)

        Example:
            >>> registry.register("custom", my_handler)
        """
        self.commands[name.lower()] = handler

    async def execute(self, command_str: str, context: CommandContext) -> str:
        """
        Execute a slash command.

        Args:
            command_str: Full command string (e.g., "/provider openai")
            context: Command execution context

        Returns:
            Result message to display to user

        Example:
            >>> result = await registry.execute("/provider openai", context)
            >>> print(result)
            'Switched to provider: OpenAI'
        """
        # Remove leading slash
        if command_str.startswith('/'):
            command_str = command_str[1:]

        # Split into command and arguments
        parts = command_str.split(maxsplit=1)
        if not parts:
            return "Error: Empty command"

        command_name = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        # Check if command exists
        if command_name not in self.commands:
            return f"Error: Unknown command '/{command_name}'. Type /help for available commands."

        # Execute command
        try:
            handler = self.commands[command_name]
            result = await handler(args, context)
            return result
        except Exception as e:
            return f"Error executing command: {e}"


# Built-in command handlers

async def cmd_help(args: str, context: CommandContext) -> str:
    """
    Show available commands.

    Usage: /help
    """
    help_text = """Available commands:

Provider Management:
  /provider <name>      Switch AI provider (openai, anthropic, google, deepseek, compatible)
  /model <name>         Switch model for current provider
  /endpoint <url>       Set custom endpoint (for compatible mode)
  /providers            List available providers
  /models               List available models from provider API (dynamic, cached)
  /refresh-models       Force refresh model list from API
  /select-model         Open interactive model selector UI

Theme Management:
  /theme <name>         Switch UI theme
  /themes               List available themes

Chat Management:
  /regen                Regenerate last AI response (new swipe)
  /retry                Retry generating last response (same swipe)
  /clear                Start fresh chat with same character
  /export [format]      Export chat (markdown, txt, or json)
  /stats                Show token usage statistics

Information:
  /help                 Show this help message

Examples:
  /provider anthropic
  /model claude-3-sonnet-20240229
  /theme cyberpunk
  /regen
  /export markdown
  /stats
"""
    return help_text.strip()


async def cmd_provider(args: str, context: CommandContext) -> str:
    """
    Switch AI provider.

    Usage: /provider <name>

    Args:
        args: Provider name (openai, anthropic, google, deepseek, compatible)
        context: Command context

    Returns:
        Success or error message
    """
    if not args:
        return "Error: Please specify a provider. Usage: /provider <name>"

    provider_name = args.strip().lower()
    available = get_available_providers()

    if provider_name not in available:
        return f"Error: Unknown provider '{provider_name}'. Available: {', '.join(available)}"

    # Special handling for compatible mode
    if provider_name == "compatible" and not context.settings.api.compatible_endpoint:
        return (
            "Error: Compatible mode requires an endpoint. "
            "Set it first with: /endpoint <url>\n"
            "Example: /endpoint http://localhost:8000/v1"
        )

    # Update settings
    old_provider = context.settings.api.provider
    context.settings.api.provider = provider_name

    try:
        # Create new provider instance
        new_provider = create_provider(
            context.settings.api,
            context.settings.generation
        )

        # Validate configuration
        is_valid, error = new_provider.validate_config()
        if not is_valid:
            context.settings.api.provider = old_provider
            return f"Error: {error}"

        # Update provider via callback
        if context.update_provider_callback:
            context.update_provider_callback(new_provider)

        # Save settings
        save_settings(context.settings)

        return f"✓ Switched to provider: {new_provider.name}"

    except Exception as e:
        context.settings.api.provider = old_provider
        return f"Error creating provider: {e}"


async def cmd_model(args: str, context: CommandContext) -> str:
    """
    Switch model for current provider.

    Usage: /model <name>

    Args:
        args: Model name
        context: Command context

    Returns:
        Success or error message
    """
    if not args:
        return "Error: Please specify a model. Usage: /model <name>"

    model_name = args.strip()

    # Get supported models from current provider
    supported = context.current_provider.get_supported_models()

    # Update settings
    old_model = context.settings.api.model
    context.settings.api.model = model_name

    try:
        # Recreate provider with new model
        new_provider = create_provider(
            context.settings.api,
            context.settings.generation
        )

        # Update provider via callback
        if context.update_provider_callback:
            context.update_provider_callback(new_provider)

        # Save settings
        save_settings(context.settings)

        # Show warning if model not in supported list
        warning = ""
        if supported and model_name not in supported:
            warning = f"\nWarning: '{model_name}' not in supported models: {', '.join(supported)}"

        return f"✓ Switched to model: {model_name}{warning}"

    except Exception as e:
        context.settings.api.model = old_model
        return f"Error switching model: {e}"


async def cmd_endpoint(args: str, context: CommandContext) -> str:
    """
    Set custom endpoint for compatible mode.

    Usage: /endpoint <url>

    Args:
        args: Endpoint URL
        context: Command context

    Returns:
        Success or error message
    """
    if not args:
        return "Error: Please specify an endpoint URL. Usage: /endpoint <url>"

    endpoint = args.strip()

    # Basic URL validation
    if not endpoint.startswith(("http://", "https://")):
        return "Error: Endpoint must start with http:// or https://"

    # Update settings
    context.settings.api.compatible_endpoint = endpoint

    # If we're in compatible mode, recreate provider
    if context.settings.api.provider == "compatible":
        try:
            new_provider = create_provider(
                context.settings.api,
                context.settings.generation
            )

            if context.update_provider_callback:
                context.update_provider_callback(new_provider)

            save_settings(context.settings)
            return f"✓ Endpoint set to: {endpoint}\n✓ Provider reloaded"

        except Exception as e:
            return f"Error reloading provider: {e}"
    else:
        # Just save for later
        save_settings(context.settings)
        return f"✓ Endpoint set to: {endpoint}\nUse /provider compatible to activate"


async def cmd_providers(args: str, context: CommandContext) -> str:
    """
    List available providers.

    Usage: /providers
    """
    providers = get_available_providers()
    current = context.settings.api.provider

    lines = ["Available providers:"]
    for provider in providers:
        marker = " (current)" if provider == current else ""
        lines.append(f"  • {provider}{marker}")

    return "\n".join(lines)


async def cmd_models(args: str, context: CommandContext) -> str:
    """
    List models for current provider.

    Fetches available models from the provider API and displays them
    with context length information. Results are cached for performance.

    Usage: /models

    Returns:
        Formatted list of available models with metadata
    """
    provider_name = context.settings.api.provider
    current_model = context.settings.api.model

    try:
        # Get cache instance
        cache = get_global_cache()

        # Prepare auth info based on provider
        api_key = context.settings.api.get_api_key() if hasattr(context.settings.api, 'get_api_key') else None
        endpoint = context.settings.api.endpoint if provider_name == "compatible" else None

        # Fetch models (uses cache if available)
        models = await cache.get_or_fetch(
            provider=provider_name,
            api_key=api_key,
            endpoint=endpoint
        )

        if not models:
            return f"No models available for {provider_name}"

        # Format output
        lines = [f"Available models for {provider_name}:"]
        for model in models:
            marker = " (current)" if model.id == current_model else ""
            context_info = f"{model.context_length:,} tokens"
            lines.append(f"  • {model.name:<40} ({context_info}){marker}")

        lines.append("")
        lines.append("Use /model <name> to switch models")

        return "\n".join(lines)

    except ModelFetchError as e:
        return f"Error fetching models: {e}\n\nTry /refresh-models to retry, or check your API key."
    except Exception as e:
        return f"Unexpected error fetching models: {e}"


async def cmd_refresh_models(args: str, context: CommandContext) -> str:
    """
    Refresh model list from provider API.

    Forces a re-fetch of models, bypassing the cache. Useful when
    the model list has changed or a previous fetch failed.

    Usage: /refresh-models

    Returns:
        Success message with model count or error message
    """
    provider_name = context.settings.api.provider

    try:
        # Get cache instance
        cache = get_global_cache()

        # Prepare auth info based on provider
        api_key = context.settings.api.get_api_key() if hasattr(context.settings.api, 'get_api_key') else None
        endpoint = context.settings.api.endpoint if provider_name == "compatible" else None

        # Fetch models with force_refresh=True
        models = await cache.get_or_fetch(
            provider=provider_name,
            api_key=api_key,
            endpoint=endpoint,
            force_refresh=True
        )

        if not models:
            return f"No models available for {provider_name}"

        return f"✓ Refreshed model list for {provider_name}\nFound {len(models)} models\n\nUse /models to see the list"

    except ModelFetchError as e:
        return f"Error refreshing models: {e}\n\nCheck your API key and network connection."
    except Exception as e:
        return f"Unexpected error refreshing models: {e}"


async def cmd_select_model(args: str, context: CommandContext) -> str:
    """
    Open model selector UI.

    Shows a searchable list of available models for the current provider.
    Allows selection via an interactive UI instead of typing model names.

    Usage: /select-model

    Returns:
        Success message or error
    """
    if not context.show_model_selector_callback:
        return "Error: Model selector UI not available"

    try:
        # Call the app's show_model_selector method
        await context.show_model_selector_callback()
        return ""  # UI will handle feedback

    except Exception as e:
        return f"Error opening model selector: {e}"


async def cmd_regen(args: str, context: CommandContext) -> str:
    """
    Regenerate last AI response as a new swipe.

    Usage: /regen
    """
    if not context.regenerate_callback:
        return "Error: Regenerate functionality not available"

    if not context.messages:
        return "Error: No messages to regenerate"

    # Check if last message is from AI
    if context.messages[-1].is_user:
        return "Error: Last message is from you. Nothing to regenerate."

    try:
        await context.regenerate_callback(as_swipe=True)
        return "✓ Regenerating response as new swipe..."
    except Exception as e:
        return f"Error regenerating: {e}"


async def cmd_retry(args: str, context: CommandContext) -> str:
    """
    Retry generating last AI response (replaces current swipe).

    Usage: /retry
    """
    if not context.regenerate_callback:
        return "Error: Regenerate functionality not available"

    if not context.messages:
        return "Error: No messages to regenerate"

    # Check if last message is from AI
    if context.messages[-1].is_user:
        return "Error: Last message is from you. Nothing to retry."

    try:
        await context.regenerate_callback(as_swipe=False)
        return "✓ Retrying response..."
    except Exception as e:
        return f"Error retrying: {e}"


async def cmd_export(args: str, context: CommandContext) -> str:
    """
    Export current chat to file.

    Usage: /export [format]

    Formats: markdown (default), txt, json
    """
    if not context.messages or not context.character or not context.metadata:
        return "Error: Chat data not available for export"

    # Parse format argument
    format_arg = args.strip().lower() or "markdown"

    if format_arg not in ("markdown", "md", "txt", "text", "json"):
        return "Error: Format must be markdown, txt, or json"

    # Normalize format
    if format_arg in ("markdown", "md"):
        format_type = "md"
        export_func = export_markdown
    elif format_arg in ("txt", "text"):
        format_type = "txt"
        export_func = export_text
    else:
        format_type = "json"
        export_func = export_json

    try:
        # Generate filename
        filename = get_export_filename(
            context.character.data.name,
            format_type
        )

        # Determine output path (save to current directory)
        output_path = Path.cwd() / filename

        # Export
        export_func(
            context.messages,
            context.character,
            context.metadata,
            output_path
        )

        return f"✓ Exported to: {output_path}"

    except Exception as e:
        return f"Error exporting: {e}"


async def cmd_stats(args: str, context: CommandContext) -> str:
    """
    Show token usage statistics.

    Usage: /stats
    """
    if not context.messages or not context.settings:
        return "Error: Chat data not available"

    model = context.settings.api.model

    # Count tokens in messages
    try:
        # Build API messages (similar to prompt builder)
        api_messages = []
        for msg in context.messages:
            api_messages.append({
                "role": "user" if msg.is_user else "assistant",
                "content": msg.get_text()
            })

        # Count tokens
        total_tokens = count_messages_tokens(api_messages, model)
        token_limit = estimate_token_limit(model)

        # Calculate percentage
        percentage = (total_tokens / token_limit) * 100 if token_limit > 0 else 0

        # Count user vs AI messages
        user_messages = sum(1 for msg in context.messages if msg.is_user)
        ai_messages = len(context.messages) - user_messages

        # Build stats display
        lines = [
            "Token Usage Statistics:",
            "",
            f"Model:           {model}",
            f"Total Messages:  {len(context.messages)}",
            f"  User:          {user_messages}",
            f"  AI:            {ai_messages}",
            "",
            f"Tokens Used:     {total_tokens:,}",
            f"Token Limit:     {token_limit:,}",
            f"Usage:           {percentage:.1f}%",
            ""
        ]

        # Add warning if high usage
        if percentage > 80:
            lines.append("⚠ Warning: Approaching context limit!")
        elif percentage > 50:
            lines.append("ℹ Note: Over 50% of context used")

        return "\n".join(lines)

    except Exception as e:
        return f"Error calculating stats: {e}"


async def cmd_clear(args: str, context: CommandContext) -> str:
    """
    Start a fresh chat with the same character.

    Usage: /clear

    Note: This will save the current chat and start a new one.
    """
    if not context.clear_chat_callback:
        return "Error: Clear chat functionality not available"

    try:
        await context.clear_chat_callback()
        return "✓ Starting fresh chat. Previous chat has been saved."
    except Exception as e:
        return f"Error clearing chat: {e}"


async def cmd_theme(args: str, context: CommandContext) -> str:
    """
    Switch UI theme.

    Usage: /theme <name>

    Args:
        args: Theme name (e.g., textual-dark, gruvbox, nord, dracula)
        context: Command context

    Returns:
        Success or error message
    """
    if not args:
        return "Error: Please specify a theme. Usage: /theme <name>\nUse /themes to see available themes."

    theme_name = args.strip().lower().replace(" ", "-")

    # Get available Textual themes from the BUILTIN_THEMES constant
    from textual.theme import BUILTIN_THEMES
    available_themes = list(BUILTIN_THEMES.keys())

    # Check if theme exists
    if theme_name not in available_themes:
        return f"Error: Unknown theme '{theme_name}'. Use /themes to see available themes."

    # Update settings
    old_theme = context.settings.theme
    context.settings.theme = theme_name

    try:
        # Save settings
        save_settings(context.settings)

        # Apply theme immediately if callback is available
        if context.reload_theme_callback:
            await context.reload_theme_callback()
            return f"✓ Theme set to: {theme_name}"
        else:
            return f"✓ Theme set to: {theme_name}\nRestart the app to see changes."

    except Exception as e:
        context.settings.theme = old_theme
        return f"Error setting theme: {e}"


async def cmd_themes(args: str, context: CommandContext) -> str:
    """
    List available themes.

    Usage: /themes
    """
    from textual.theme import BUILTIN_THEMES
    available_themes = sorted(list(BUILTIN_THEMES.keys()))
    current = context.settings.theme

    lines = ["Available Textual themes:"]
    for theme_name in available_themes:
        marker = " (current)" if theme_name == current else ""
        lines.append(f"  • {theme_name}{marker}")

    return "\n".join(lines)
