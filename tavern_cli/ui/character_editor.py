"""
Character editor screen.

This module provides a TUI for editing character card fields with
tabbed interface, validation, and token counting.

Classes:
    CharacterEditor: Modal screen for editing character cards
"""

from typing import Optional, Callable
from pathlib import Path
from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Static, Input, Button, TabbedContent, TabPane, Label
from textual.binding import Binding
from PIL import Image
from tavern_cli.models.character import CharacterCard
from tavern_cli.ui.widgets.text_area_editor import TextAreaEditor
from tavern_cli.storage import characters


class CharacterEditor(ModalScreen):
    """
    Modal screen for editing character cards.

    Provides a tabbed interface for editing all character fields
    with real-time validation and token counting.

    Bindings:
        Ctrl+S: Save character
        Escape: Cancel editing

    Example:
        >>> def on_save(character):
        ...     print(f"Saved: {character.data.name}")
        >>> editor = CharacterEditor(
        ...     character=my_character,
        ...     on_save=on_save
        ... )
        >>> app.push_screen(editor)
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("ctrl+s", "save", "Save", show=True),
    ]

    CSS = """
    CharacterEditor {
        align: center middle;
    }

    #editor-container {
        width: 90;
        height: 40;
        background: $panel;
        border: thick $primary;
        padding: 1 2;
    }

    #editor-title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }

    TabbedContent {
        height: 1fr;
        margin-bottom: 1;
    }

    .field-row {
        height: auto;
        margin-bottom: 1;
    }

    .field-label {
        text-style: bold;
        color: $text;
        width: 20;
    }

    .field-input {
        width: 1fr;
    }

    #button-row {
        height: 3;
        align: center middle;
    }

    #error-message {
        color: $error;
        text-align: center;
        margin: 1;
    }
    """

    def __init__(
        self,
        character: CharacterCard,
        character_path: Path,
        on_save: Optional[Callable[[CharacterCard], None]] = None
    ):
        """
        Initialize character editor.

        Args:
            character: CharacterCard to edit
            character_path: Path to the character PNG file
            on_save: Callback when character is saved
        """
        super().__init__()
        self.character = character
        self.character_path = character_path
        self.on_save = on_save
        self.error_message = ""

    def compose(self) -> ComposeResult:
        """Compose the editor UI."""
        with Container(id="editor-container"):
            yield Static(
                f"Edit Character: {self.character.data.name}",
                id="editor-title"
            )

            # Tabbed content
            with TabbedContent():
                # Basic Info Tab
                with TabPane("Basic Info", id="tab-basic"):
                    with Vertical():
                        # Name (required)
                        with Horizontal(classes="field-row"):
                            yield Label("Name *", classes="field-label")
                            yield Input(
                                value=self.character.data.name,
                                placeholder="Character name (required)",
                                id="name-input",
                                classes="field-input"
                            )

                        # Description
                        yield TextAreaEditor(
                            label="Description",
                            initial_value=self.character.data.description or "",
                            max_height=10,
                            id="description-editor"
                        )

                        # Personality
                        yield TextAreaEditor(
                            label="Personality",
                            initial_value=self.character.data.personality or "",
                            max_height=10,
                            id="personality-editor"
                        )

                        # Scenario
                        yield TextAreaEditor(
                            label="Scenario",
                            initial_value=self.character.data.scenario or "",
                            max_height=8,
                            id="scenario-editor"
                        )

                # Greetings Tab
                with TabPane("Greetings", id="tab-greetings"):
                    with Vertical():
                        # First Message
                        yield TextAreaEditor(
                            label="First Message",
                            initial_value=self.character.data.first_mes or "",
                            max_height=8,
                            id="first-mes-editor"
                        )

                        # TODO: Alternate greetings list (Phase 7b+)
                        yield Static(
                            "Alternate greetings editing coming soon...",
                            classes="field-label"
                        )

                # Advanced Tab
                with TabPane("Advanced", id="tab-advanced"):
                    with Vertical():
                        # Example Dialogue
                        yield TextAreaEditor(
                            label="Example Dialogue",
                            initial_value=self.character.data.mes_example or "",
                            max_height=10,
                            id="example-editor"
                        )

                        # System Prompt Override
                        yield TextAreaEditor(
                            label="System Prompt Override",
                            initial_value=self.character.data.system_prompt or "",
                            max_height=6,
                            id="system-prompt-editor",
                            show_tokens=True
                        )

                        # Post-History Instructions
                        yield TextAreaEditor(
                            label="Post-History Instructions",
                            initial_value=self.character.data.post_history_instructions or "",
                            max_height=6,
                            id="post-history-editor",
                            show_tokens=True
                        )

                        # Tags
                        with Horizontal(classes="field-row"):
                            yield Label("Tags", classes="field-label")
                            yield Input(
                                value=", ".join(self.character.data.tags) if self.character.data.tags else "",
                                placeholder="comma, separated, tags",
                                id="tags-input",
                                classes="field-input"
                            )

                        # Creator
                        with Horizontal(classes="field-row"):
                            yield Label("Creator", classes="field-label")
                            yield Input(
                                value=self.character.data.creator or "",
                                placeholder="Creator name",
                                id="creator-input",
                                classes="field-input"
                            )

            # Error message
            if self.error_message:
                yield Static(self.error_message, id="error-message")

            # Buttons
            with Horizontal(id="button-row"):
                yield Button("Save (Ctrl+S)", variant="primary", id="save-button")
                yield Button("Cancel (Esc)", variant="default", id="cancel-button")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save-button":
            self.action_save()
        elif event.button.id == "cancel-button":
            self.action_cancel()

    def action_save(self) -> None:
        """Save the character."""
        # Get values from inputs
        name = self.query_one("#name-input", Input).value.strip()

        # Validate
        if not name:
            self.error_message = "Error: Character name is required"
            self.refresh()
            return

        # Update character data
        self.character.data.name = name
        self.character.data.description = self.query_one("#description-editor", TextAreaEditor).value
        self.character.data.personality = self.query_one("#personality-editor", TextAreaEditor).value
        self.character.data.scenario = self.query_one("#scenario-editor", TextAreaEditor).value
        self.character.data.first_mes = self.query_one("#first-mes-editor", TextAreaEditor).value
        self.character.data.mes_example = self.query_one("#example-editor", TextAreaEditor).value
        self.character.data.system_prompt = self.query_one("#system-prompt-editor", TextAreaEditor).value
        self.character.data.post_history_instructions = self.query_one("#post-history-editor", TextAreaEditor).value

        # Parse tags
        tags_input = self.query_one("#tags-input", Input).value.strip()
        if tags_input:
            self.character.data.tags = [tag.strip() for tag in tags_input.split(",")]
        else:
            self.character.data.tags = []

        # Creator
        self.character.data.creator = self.query_one("#creator-input", Input).value.strip()

        # Save character to file
        try:
            # Load the existing avatar image
            avatar_image = Image.open(self.character_path)

            # Save character with the existing avatar
            characters.save_character(
                self.character,
                avatar_image,
                self.character_path
            )
        except Exception as e:
            self.error_message = f"Error saving character: {e}"
            self.refresh()
            return

        # Call callback
        if self.on_save:
            self.on_save(self.character)

        self.dismiss(self.character)

    def action_cancel(self) -> None:
        """Cancel editing."""
        self.dismiss(None)
