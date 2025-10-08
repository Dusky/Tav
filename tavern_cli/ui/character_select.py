"""
Character selection screen with fuzzy search.

This module provides an interactive character selection screen with:
- Searchable character list
- Fuzzy matching
- Preview panel
- Multiple sort options
"""

from pathlib import Path
from typing import Optional
from textual.app import ComposeResult
from textual.screen import Screen
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Static, Input, ListView, ListItem, Label
from textual.binding import Binding
from textual import events

from tavern_cli.storage import characters
from tavern_cli.models.character import CharacterCard


class CharacterSelectScreen(Screen):
    """
    Interactive character selection screen.

    Features:
    - Type to search/filter characters
    - Arrow keys to navigate
    - Enter to select
    - Esc to cancel
    - Preview panel showing character details
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("ctrl+c", "cancel", "Cancel", show=False),
    ]

    CSS = """
    CharacterSelectScreen {
        align: center middle;
    }

    #select-container {
        width: 100;
        height: 35;
        background: $panel;
        border: thick $primary;
    }

    #title {
        dock: top;
        height: 3;
        content-align: center middle;
        text-style: bold;
        background: $primary;
        color: $text;
    }

    #main-content {
        height: 1fr;
    }

    #left-panel {
        width: 45;
        height: 1fr;
        border-right: solid $primary;
    }

    #search-container {
        height: 3;
        padding: 0 1;
    }

    #search-input {
        margin: 1 0;
    }

    #character-list {
        height: 1fr;
        border: none;
    }

    #right-panel {
        width: 1fr;
        height: 1fr;
        padding: 1 2;
    }

    #preview-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    #preview-content {
        height: 1fr;
    }

    .character-item {
        padding: 0 1;
    }

    .no-characters {
        text-align: center;
        color: $text-muted;
        margin-top: 5;
    }

    #footer {
        dock: bottom;
        height: 1;
        background: $panel;
        content-align: center middle;
        color: $text-muted;
    }
    """

    def __init__(self, data_dir: Path):
        """
        Initialize character select screen.

        Args:
            data_dir: Path to data directory containing characters
        """
        super().__init__()
        self.data_dir = data_dir
        self.characters_dir = data_dir / "characters"
        self.all_characters: list[tuple[str, CharacterCard]] = []
        self.filtered_characters: list[tuple[str, CharacterCard]] = []
        self.selected_character: Optional[CharacterCard] = None
        self.selected_index = 0

    def compose(self) -> ComposeResult:
        """Compose the character select layout."""
        with Container(id="select-container"):
            yield Static("Select a Character", id="title")

            with Horizontal(id="main-content"):
                # Left panel: Search and list
                with Vertical(id="left-panel"):
                    with Container(id="search-container"):
                        yield Input(
                            placeholder="Type to search...",
                            id="search-input"
                        )

                    yield ListView(id="character-list")

                # Right panel: Preview
                with Vertical(id="right-panel"):
                    yield Static("Character Preview", id="preview-title")
                    yield Static("", id="preview-content")

            yield Static("Enter to select  •  Esc to cancel  •  ↑↓ to navigate", id="footer")

    async def on_mount(self) -> None:
        """Load characters when screen is mounted."""
        await self.load_characters()
        self.query_one("#search-input", Input).focus()

    async def load_characters(self) -> None:
        """Load all characters from the characters directory."""
        try:
            # Get list of character files
            char_names = characters.list_characters(self.characters_dir)

            # Load each character
            self.all_characters = []
            for char_name in char_names:
                try:
                    char_path = characters.get_character_path(char_name, self.data_dir)
                    character = characters.load_character(char_path)
                    self.all_characters.append((char_name, character))
                except Exception as e:
                    # Skip characters that fail to load
                    continue

            # Sort alphabetically by character name
            self.all_characters.sort(key=lambda x: x[1].data.name.lower())

            # Initially show all characters
            self.filtered_characters = self.all_characters.copy()

            # Populate list
            await self.update_character_list()

        except Exception as e:
            # Handle error loading characters
            list_view = self.query_one("#character-list", ListView)
            await list_view.clear()
            list_view.append(ListItem(Label(f"Error loading characters: {e}")))

    async def update_character_list(self, filter_text: str = "") -> None:
        """
        Update the character list based on filter text.

        Args:
            filter_text: Search filter string
        """
        list_view = self.query_one("#character-list", ListView)
        await list_view.clear()

        if not filter_text:
            # Show all characters
            self.filtered_characters = self.all_characters.copy()
        else:
            # Filter by fuzzy match
            self.filtered_characters = self.fuzzy_filter(filter_text)

        # Populate list
        if not self.filtered_characters:
            list_view.append(
                ListItem(
                    Label("No characters found", classes="no-characters")
                )
            )
        else:
            for char_name, character in self.filtered_characters:
                # Create list item with character name
                item = ListItem(
                    Label(character.data.name, classes="character-item")
                )
                list_view.append(item)

        # Select first item by default
        if self.filtered_characters:
            self.selected_index = 0
            list_view.index = 0
            await self.update_preview()

    def fuzzy_filter(self, search_text: str) -> list[tuple[str, CharacterCard]]:
        """
        Fuzzy filter characters by search text.

        Matches against character name, tags, and description.

        Args:
            search_text: Text to search for

        Returns:
            List of matching (name, character) tuples
        """
        search_lower = search_text.lower()
        matches = []

        for char_name, character in self.all_characters:
            # Check character name
            if search_lower in character.data.name.lower():
                matches.append((char_name, character))
                continue

            # Check tags
            if character.data.tags:
                if any(search_lower in tag.lower() for tag in character.data.tags):
                    matches.append((char_name, character))
                    continue

            # Check description
            if character.data.description and search_lower in character.data.description.lower():
                matches.append((char_name, character))
                continue

        return matches

    async def update_preview(self) -> None:
        """Update the preview panel with selected character details."""
        preview = self.query_one("#preview-content", Static)

        if not self.filtered_characters:
            preview.update("No character selected")
            return

        # Get selected character
        if 0 <= self.selected_index < len(self.filtered_characters):
            char_name, character = self.filtered_characters[self.selected_index]

            # Build preview text
            lines = []
            lines.append(f"[bold cyan]{character.data.name}[/]")
            lines.append("")

            if character.data.creator:
                lines.append(f"[dim]Creator:[/] {character.data.creator}")
                lines.append("")

            if character.data.tags:
                tags_str = ", ".join(character.data.tags[:5])
                if len(character.data.tags) > 5:
                    tags_str += f", +{len(character.data.tags) - 5} more"
                lines.append(f"[dim]Tags:[/] {tags_str}")
                lines.append("")

            if character.data.description:
                # Show first 300 characters of description
                desc = character.data.description
                if len(desc) > 300:
                    desc = desc[:297] + "..."
                lines.append(f"[dim]Description:[/]")
                lines.append(desc)
                lines.append("")

            if character.data.first_mes:
                # Show first message preview
                first_msg = character.data.first_mes
                if len(first_msg) > 200:
                    first_msg = first_msg[:197] + "..."
                lines.append(f"[dim]First Message:[/]")
                lines.append(first_msg)

            preview.update("\n".join(lines))

    async def on_input_changed(self, event: Input.Changed) -> None:
        """Handle search input changes."""
        if event.input.id == "search-input":
            await self.update_character_list(event.value)

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle character selection from list."""
        if event.list_view.id == "character-list":
            self.selected_index = event.list_view.index
            await self.update_preview()

    async def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Handle character highlighting."""
        if event.list_view.id == "character-list":
            self.selected_index = event.list_view.index
            await self.update_preview()

    def action_cancel(self) -> None:
        """Cancel character selection."""
        self.selected_character = None
        self.dismiss(None)

    async def on_key(self, event: events.Key) -> None:
        """Handle key presses."""
        if event.key == "enter":
            # Check if search input is focused
            search_input = self.query_one("#search-input", Input)
            if search_input.has_focus:
                # Move focus to list
                list_view = self.query_one("#character-list", ListView)
                list_view.focus()
                return

            # Select current character
            if self.filtered_characters and 0 <= self.selected_index < len(self.filtered_characters):
                char_name, character = self.filtered_characters[self.selected_index]
                self.dismiss(character)
