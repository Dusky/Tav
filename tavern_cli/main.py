"""
CLI entry point for Tav.

This module provides the command-line interface for Tav using Click.
It handles commands for chatting, importing characters, listing characters,
and managing the application.

Commands:
    chat: Start a chat with a character
    import: Import a character PNG file
    list: List all available characters
    config: Show or edit configuration
"""

import sys
from pathlib import Path
from typing import Optional
import click
import asyncio

from tavern_cli.storage import characters, chats, config
from tavern_cli.models.character import CharacterCard
from tavern_cli.ui.app import start_chat


@click.group(invoke_without_command=True)
@click.pass_context
@click.version_option(version="0.1.0")
def cli(ctx) -> None:
    """
    Tav - Terminal-based AI roleplay chat.

    A keyboard-driven, distraction-free chat interface for AI roleplay
    using character cards and OpenAI-compatible APIs.
    """
    # If no command specified, run character selector
    if ctx.invoked_subcommand is None:
        ctx.invoke(select)


@cli.command()
@click.argument("character_name", required=False)
@click.option(
    "--new",
    is_flag=True,
    help="Start a new chat instead of continuing the latest"
)
@click.option(
    "--chat-id",
    type=str,
    help="Specific chat ID to load (default: latest chat)"
)
@click.option(
    "--provider",
    type=click.Choice(["openai", "anthropic", "google", "deepseek", "compatible"], case_sensitive=False),
    help="AI provider to use (overrides settings.yaml)"
)
@click.option(
    "--model",
    type=str,
    help="Model to use (overrides settings.yaml)"
)
@click.option(
    "--endpoint",
    type=str,
    help="API endpoint URL (for compatible mode)"
)
def chat(
    character_name: Optional[str],
    new: bool,
    chat_id: Optional[str],
    provider: Optional[str],
    model: Optional[str],
    endpoint: Optional[str]
) -> None:
    """
    Start a chat with a character.

    CHARACTER_NAME can be either:
    - Name of a character in the characters directory (e.g., "alice")
    - Path to a character PNG file (e.g., "./my_character.png")
    - Omitted to show character selector

    Examples:
        tav chat                                # Show character selector
        tav chat alice                          # Chat with Alice (latest chat)
        tav chat alice --new                    # Start new chat with Alice
        tav chat ./character.png                # Chat with character from PNG file
        tav chat alice --provider anthropic     # Use Anthropic/Claude
        tav chat alice --model gpt-4            # Override model
        tav chat alice --provider compatible --endpoint http://localhost:11434/v1
    """
    # Load settings
    settings = config.load_settings()
    data_dir = settings.get_data_path()

    # If no character specified, show selector
    if not character_name:
        from tavern_cli.ui.character_launcher import launch_character_selector
        asyncio.run(launch_character_selector(data_dir, settings, new))
        return

    # Override settings with CLI flags if provided
    if provider:
        settings.api.provider = provider.lower()
        click.echo(f"Using provider: {provider}")

    if model:
        settings.api.model = model
        click.echo(f"Using model: {model}")

    if endpoint:
        if settings.api.provider == "compatible":
            settings.api.compatible_endpoint = endpoint
            click.echo(f"Using endpoint: {endpoint}")
        elif settings.api.provider == "openai":
            settings.api.endpoint = endpoint
            click.echo(f"Using endpoint: {endpoint}")
        else:
            click.echo(f"Warning: --endpoint only used with compatible or openai provider", err=True)

    try:
        # Find the character file
        char_path = characters.find_character(character_name, data_dir)

        if char_path is None:
            click.echo(f"Error: Character '{character_name}' not found.", err=True)
            click.echo(f"\nSearched in:", err=True)
            click.echo(f"  - {data_dir / 'characters'}", err=True)
            click.echo(f"  - Current directory", err=True)
            click.echo(f"\nUse 'tav list' to see available characters.", err=True)
            click.echo(f"Use 'tav import <file>' to add a new character.", err=True)
            sys.exit(1)

        # Load the character
        click.echo(f"Loading character from {char_path.name}...")
        character = characters.load_character(char_path)

        click.echo(f"Loaded: {character.data.name}")

        # Determine chat file path
        if chat_id:
            # Use specific chat ID
            chat_file_path = chats.get_chat_path(
                character.data.name,
                chat_id,
                data_dir
            )

            if not chat_file_path.exists():
                click.echo(f"Error: Chat '{chat_id}' not found.", err=True)
                sys.exit(1)

        elif new:
            # Create new chat
            new_chat_id = chats.generate_chat_id(character.data.name)
            chat_file_path = chats.get_chat_path(
                character.data.name,
                new_chat_id,
                data_dir
            )

        else:
            # Use latest chat or create new one
            latest_chat = chats.get_latest_chat_path(character.data.name, data_dir)

            if latest_chat:
                chat_file_path = latest_chat
            else:
                # No existing chats, create new one
                new_chat_id = chats.generate_chat_id(character.data.name)
                chat_file_path = chats.get_chat_path(
                    character.data.name,
                    new_chat_id,
                    data_dir
                )

        # Load chat history if file exists
        metadata = None
        messages = []

        if chat_file_path.exists():
            click.echo(f"Loading chat from {chat_file_path.name}...")
            metadata, messages = asyncio.run(chats.load_chat(chat_file_path))
            click.echo(f"Loaded {len(messages)} messages.")

        # Start the chat UI
        asyncio.run(start_chat(character, char_path, chat_file_path, metadata, messages))

    except characters.CharacterStorageError as e:
        click.echo(f"Error loading character: {e}", err=True)
        sys.exit(1)
    except chats.ChatStorageError as e:
        click.echo(f"Error loading chat: {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except KeyboardInterrupt:
        click.echo("\nGoodbye!")
        sys.exit(0)
    except Exception as e:
        import traceback
        click.echo(f"Unexpected error: {e}", err=True)
        click.echo("\nFull traceback:", err=True)
        traceback.print_exc()
        sys.exit(1)


@cli.command()
def select() -> None:
    """
    Launch character selector interface.

    Shows an interactive character selection screen where you can:
    - Browse all available characters
    - Start a new chat
    - Continue the latest chat
    - View character details

    This is the default command when you run 'tav' with no arguments.
    """
    settings = config.load_settings()
    data_dir = settings.get_data_path()

    from tavern_cli.ui.character_launcher import launch_character_selector
    asyncio.run(launch_character_selector(data_dir, settings, False))


@cli.command()
@click.argument("png_file", type=click.Path(exists=True, path_type=Path))
def import_character(png_file: Path) -> None:
    """
    Import a character PNG file.

    Copies the character PNG to the characters directory and validates
    that it contains valid character card data.

    PNG_FILE should be a character card PNG file (from SillyTavern, etc.)

    Example:
        tav import alice.png
    """
    # Load settings
    settings = config.load_settings()
    data_dir = settings.get_data_path()

    try:
        # Import the character
        click.echo(f"Importing character from {png_file}...")

        character_name = characters.import_character(png_file, data_dir)

        # Load the imported character to show info
        char_path = characters.get_character_path(character_name, data_dir)
        character = characters.load_character(char_path)

        click.echo(f"\n✓ Successfully imported: {character.data.name}")
        click.echo(f"  Saved as: {character_name}.png")

        if character.data.creator:
            click.echo(f"  Creator: {character.data.creator}")

        if character.data.tags:
            click.echo(f"  Tags: {', '.join(character.data.tags)}")

        click.echo(f"\nTo start chatting: tav chat {character_name}")

    except characters.CharacterStorageError as e:
        click.echo(f"Error importing character: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        sys.exit(1)


@cli.command()
def list_characters() -> None:
    """
    List all available characters.

    Shows all character PNG files in the characters directory.

    Example:
        tav list
    """
    # Load settings
    settings = config.load_settings()
    data_dir = settings.get_data_path()

    # Get characters directory
    char_dir = data_dir / "characters"

    # List characters
    char_list = characters.list_characters(char_dir)

    if not char_list:
        click.echo("No characters found.")
        click.echo(f"\nCharacters directory: {char_dir}")
        click.echo(f"\nUse 'tav import <file>' to add characters.")
        return

    click.echo(f"Available characters ({len(char_list)}):\n")

    # Display each character with details
    for char_name in char_list:
        try:
            char_path = characters.get_character_path(char_name, data_dir)
            character = characters.load_character(char_path)

            click.echo(f"  • {character.data.name}")

            if character.data.creator:
                click.echo(f"    Creator: {character.data.creator}")

            if character.data.tags:
                tags_str = ", ".join(character.data.tags[:3])  # Show first 3 tags
                if len(character.data.tags) > 3:
                    tags_str += f", +{len(character.data.tags) - 3} more"
                click.echo(f"    Tags: {tags_str}")

            # Show first line of description
            desc_preview = character.data.description.split('\n')[0]
            if len(desc_preview) > 60:
                desc_preview = desc_preview[:57] + "..."
            click.echo(f"    {desc_preview}")

            click.echo()

        except Exception as e:
            # If loading fails, just show the filename
            click.echo(f"  • {char_name} (error loading: {e})")
            click.echo()

    click.echo(f"Characters directory: {char_dir}")


@cli.command()
@click.option(
    "--show",
    is_flag=True,
    help="Show current configuration"
)
@click.option(
    "--init",
    is_flag=True,
    help="Create default configuration file"
)
def configure(show: bool, init: bool) -> None:
    """
    Show or initialize configuration.

    Examples:
        tav config --show    # Display current settings
        tav config --init    # Create default settings.yaml
    """
    # Load settings
    settings = config.load_settings()
    data_dir = settings.get_data_path()
    config_path = config.get_settings_path(data_dir)

    if init:
        # Create default configuration
        if config_path.exists():
            click.echo(f"Configuration already exists at: {config_path}")
            click.echo("Edit it manually or delete it to create a new one.")
            return

        config.save_settings(settings, config_path)
        click.echo(f"✓ Created configuration file: {config_path}")
        click.echo(f"\nEdit this file to configure API keys, model, etc.")
        return

    if show:
        # Display current settings
        click.echo(f"Configuration file: {config_path}")
        click.echo(f"Exists: {config_path.exists()}\n")

        click.echo("Current settings:\n")

        click.echo(f"API Provider: {settings.api.provider}")
        click.echo(f"Model: {settings.api.model}")
        click.echo(f"Endpoint: {settings.api.endpoint}")

        # Show if API key is configured (but don't show the actual key)
        api_key = settings.api.get_api_key()
        if api_key:
            click.echo(f"API Key: Configured (from {'env var' if not settings.api.openai_key else 'settings file'})")
        else:
            click.echo(f"API Key: Not configured ❌")

        click.echo(f"\nGeneration:")
        click.echo(f"  Temperature: {settings.generation.temperature}")
        click.echo(f"  Max Tokens: {settings.generation.max_tokens}")
        click.echo(f"  Top-p: {settings.generation.top_p}")

        click.echo(f"\nContext:")
        click.echo(f"  Max Context: {settings.context.max_context}")
        click.echo(f"  Lorebook Budget: {settings.context.lorebook_budget}")

        click.echo(f"\nApp:")
        click.echo(f"  Data Directory: {settings.get_data_path()}")
        click.echo(f"  User Name: {settings.user_name}")
        click.echo(f"  Theme: {settings.theme}")

        return

    # Default: show help
    click.echo("Use --show to display configuration or --init to create config file.")
    click.echo("See 'tav config --help' for more options.")


if __name__ == "__main__":
    cli()
