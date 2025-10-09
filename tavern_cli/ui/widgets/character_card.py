"""
Character card widget for displaying character information.

This module provides a beautiful widget for displaying character
details, including name, description, tags, and stats.

Classes:
    CharacterCard: Widget for displaying character information
"""

from textual.widget import Widget
from textual.widgets import Static
from textual.containers import Vertical, Horizontal
from rich.text import Text
from rich.panel import Panel
from tavern_cli.models.character import CharacterCard as CharacterCardModel


class CharacterCard(Vertical):
    """
    Widget for displaying character information.

    Shows a beautifully formatted card with character details,
    including name, creator, description, tags, and stats.

    Attributes:
        character: CharacterCard model instance

    Example:
        >>> card = CharacterCard(character)
    """

    DEFAULT_CSS = """
    CharacterCard {
        width: auto;
        height: auto;
        background: $surface;
        border: thick $primary;
        padding: 2;
    }

    CharacterCard .card-header {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        height: 3;
    }

    CharacterCard .card-section {
        margin-bottom: 1;
        height: auto;
    }

    CharacterCard .section-label {
        text-style: bold;
        color: $text;
    }

    CharacterCard .section-value {
        color: $text-muted;
        margin-left: 2;
    }

    CharacterCard .tag-list {
        margin-top: 1;
        height: auto;
    }

    CharacterCard .tag {
        background: $secondary;
        color: $background;
        padding: 0 1;
        margin: 0 1;
    }

    CharacterCard .stat {
        color: $text-muted;
    }

    CharacterCard .description {
        color: $text;
        margin: 1 0;
        padding: 1;
        background: $background;
        border: solid $border;
    }
    """

    def __init__(self, character: CharacterCardModel, **kwargs):
        """
        Initialize character card.

        Args:
            character: CharacterCard model instance
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.character = character

    def compose(self):
        """Compose the character card layout."""
        # Header with character name
        yield Static(
            f"◆ {self.character.data.name} ◆",
            classes="card-header"
        )

        # Creator info (if available)
        if self.character.data.creator:
            yield Static(
                f"Created by: {self.character.data.creator}",
                classes="section-value"
            )

        # Description
        if self.character.data.description:
            # Truncate long descriptions
            desc = self.character.data.description
            if len(desc) > 300:
                desc = desc[:297] + "..."

            yield Static(desc, classes="description")

        # Tags
        if self.character.data.tags:
            tag_line = Text()
            tag_line.append("Tags: ", style="bold")
            for i, tag in enumerate(self.character.data.tags[:10]):  # Max 10 tags
                if i > 0:
                    tag_line.append(" ", style="")
                tag_line.append(f"[{tag}]", style="on #555555")

            yield Static(tag_line, classes="tag-list")

        # Stats section
        stats_text = Text()
        stats_text.append("\nCharacter Info:\n", style="bold")

        # Personality
        if self.character.data.personality:
            personality = self.character.data.personality
            if len(personality) > 100:
                personality = personality[:97] + "..."
            stats_text.append(f"  Personality: {personality}\n", style="dim")

        # Scenario
        if self.character.data.scenario:
            scenario = self.character.data.scenario
            if len(scenario) > 100:
                scenario = scenario[:97] + "..."
            stats_text.append(f"  Scenario: {scenario}\n", style="dim")

        # First message preview
        if self.character.data.first_mes:
            first_mes = self.character.data.first_mes
            if len(first_mes) > 100:
                first_mes = first_mes[:97] + "..."
            stats_text.append(f"  First Message: {first_mes}\n", style="dim")

        # Example messages count
        example_count = len(self.character.data.mes_example.split("\n")) if self.character.data.mes_example else 0
        if example_count > 0:
            stats_text.append(f"  Example Dialogs: {example_count} messages\n", style="dim")

        yield Static(stats_text, classes="stat")


class CompactCharacterCard(Static):
    """
    Compact character card for list views.

    A single-line or few-line representation of a character.

    Example:
        >>> card = CompactCharacterCard(character)
    """

    DEFAULT_CSS = """
    CompactCharacterCard {
        width: 100%;
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 0;
    }

    CompactCharacterCard:hover {
        background: $primary;
        color: $background;
    }
    """

    def __init__(self, character: CharacterCardModel, **kwargs):
        """
        Initialize compact character card.

        Args:
            character: CharacterCard model instance
            **kwargs: Additional widget arguments
        """
        super().__init__(**kwargs)
        self.character = character

    def render(self) -> Text:
        """
        Render compact card.

        Returns:
            Rich Text with character summary
        """
        text = Text()

        # Name
        text.append(f"◆ {self.character.data.name}", style="bold cyan")

        # Creator
        if self.character.data.creator:
            text.append(f" by {self.character.data.creator}", style="dim")

        # Tags (first 3)
        if self.character.data.tags:
            text.append(" │ ", style="dim")
            tags = ", ".join(self.character.data.tags[:3])
            if len(self.character.data.tags) > 3:
                tags += f" +{len(self.character.data.tags) - 3}"
            text.append(tags, style="magenta")

        # Short description
        if self.character.data.description:
            text.append("\n  ", style="")
            desc = self.character.data.description[:80]
            if len(self.character.data.description) > 80:
                desc += "..."
            text.append(desc, style="dim")

        return text
