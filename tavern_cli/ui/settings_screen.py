"""
Interactive settings editor screen.

This module provides a TUI form for editing application settings
with live preview and validation.
"""

from pathlib import Path
from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.containers import Container, Vertical, Horizontal, Grid
from textual.widgets import Static, Input, Select, Button, Label
from textual.binding import Binding

from tavern_cli.storage.config import AppSettings, save_settings, get_settings_path
from tavern_cli.api.factory import get_available_providers


class SettingsScreen(ModalScreen):
    """
    Interactive settings editor.

    Features:
    - Edit provider, model, and generation settings
    - Masked API key display
    - Live validation
    - Save or cancel changes
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("ctrl+s", "save", "Save", show=True),
    ]

    CSS = """
    SettingsScreen {
        align: center middle;
    }

    #settings-container {
        width: 80;
        height: auto;
        max-height: 90%;
        background: $panel;
        border: thick $primary;
        padding: 1 2;
    }

    #settings-title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    .settings-group {
        margin-bottom: 1;
        border: solid $primary-background;
        padding: 1;
    }

    .group-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    .setting-row {
        height: auto;
        margin-bottom: 1;
    }

    .setting-label {
        width: 25;
        content-align: left middle;
    }

    .setting-input {
        width: 1fr;
    }

    #button-row {
        height: 3;
        margin-top: 1;
        align: center middle;
    }

    Button {
        margin: 0 1;
    }

    .error-text {
        color: $error;
        text-align: center;
        margin-top: 1;
    }
    """

    def __init__(self, settings: AppSettings, data_dir: Path):
        """
        Initialize settings screen.

        Args:
            settings: Current application settings
            data_dir: Path to data directory
        """
        super().__init__()
        self.settings = settings.model_copy(deep=True)  # Work on a copy
        self.data_dir = data_dir
        self.error_message = ""

    def compose(self) -> ComposeResult:
        """Compose the settings editor layout."""
        with Container(id="settings-container"):
            yield Static("Application Settings", id="settings-title")

            # API Settings
            with Vertical(classes="settings-group"):
                yield Static("API Configuration", classes="group-title")

                # Provider selection
                with Horizontal(classes="setting-row"):
                    yield Label("Provider:", classes="setting-label")
                    yield Select(
                        [(p.title(), p) for p in get_available_providers()],
                        value=self.settings.api.provider,
                        id="provider-select",
                        classes="setting-input"
                    )

                # Model
                with Horizontal(classes="setting-row"):
                    yield Label("Model:", classes="setting-label")
                    yield Input(
                        value=self.settings.api.model,
                        placeholder="e.g., gpt-4-turbo-preview",
                        id="model-input",
                        classes="setting-input"
                    )

                # API Keys (masked)
                with Horizontal(classes="setting-row"):
                    yield Label("OpenAI API Key:", classes="setting-label")
                    yield Input(
                        value=self.settings.api.openai_key,
                        placeholder="Leave empty to use env var",
                        password=True,
                        id="openai-key-input",
                        classes="setting-input"
                    )

                with Horizontal(classes="setting-row"):
                    yield Label("Anthropic API Key:", classes="setting-label")
                    yield Input(
                        value=self.settings.api.anthropic_key,
                        placeholder="Leave empty to use env var",
                        password=True,
                        id="anthropic-key-input",
                        classes="setting-input"
                    )

                with Horizontal(classes="setting-row"):
                    yield Label("Google API Key:", classes="setting-label")
                    yield Input(
                        value=self.settings.api.google_key,
                        placeholder="Leave empty to use env var",
                        password=True,
                        id="google-key-input",
                        classes="setting-input"
                    )

                # Compatible endpoint
                with Horizontal(classes="setting-row"):
                    yield Label("Compatible Endpoint:", classes="setting-label")
                    yield Input(
                        value=self.settings.api.compatible_endpoint,
                        placeholder="e.g., http://localhost:8000/v1",
                        id="endpoint-input",
                        classes="setting-input"
                    )

            # Generation Settings
            with Vertical(classes="settings-group"):
                yield Static("Generation Parameters", classes="group-title")

                with Horizontal(classes="setting-row"):
                    yield Label("Temperature:", classes="setting-label")
                    yield Input(
                        value=str(self.settings.generation.temperature),
                        placeholder="0.0-2.0",
                        id="temperature-input",
                        classes="setting-input"
                    )

                with Horizontal(classes="setting-row"):
                    yield Label("Max Tokens:", classes="setting-label")
                    yield Input(
                        value=str(self.settings.generation.max_tokens),
                        placeholder="e.g., 500",
                        id="max-tokens-input",
                        classes="setting-input"
                    )

                with Horizontal(classes="setting-row"):
                    yield Label("Top P:", classes="setting-label")
                    yield Input(
                        value=str(self.settings.generation.top_p),
                        placeholder="0.0-1.0",
                        id="top-p-input",
                        classes="setting-input"
                    )

            # App Settings
            with Vertical(classes="settings-group"):
                yield Static("Application Settings", classes="group-title")

                with Horizontal(classes="setting-row"):
                    yield Label("User Name:", classes="setting-label")
                    yield Input(
                        value=self.settings.user_name,
                        placeholder="Your name in chats",
                        id="username-input",
                        classes="setting-input"
                    )

                with Horizontal(classes="setting-row"):
                    yield Label("Theme:", classes="setting-label")
                    # Get Textual's built-in themes
                    from textual.theme import BUILTIN_THEMES
                    available_themes = sorted(list(BUILTIN_THEMES.keys()))
                    # Create (display_name, value) tuples for Select widget
                    theme_options = [(name, name) for name in available_themes]
                    yield Select(
                        theme_options,
                        value=self.settings.theme,
                        id="theme-select",
                        classes="setting-input"
                    )

            # Error message
            if self.error_message:
                yield Static(self.error_message, classes="error-text")

            # Buttons
            with Horizontal(id="button-row"):
                yield Button("Save (Ctrl+S)", variant="primary", id="save-button")
                yield Button("Cancel (Esc)", variant="default", id="cancel-button")

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save-button":
            await self.action_save()
        elif event.button.id == "cancel-button":
            self.action_cancel()

    async def action_save(self) -> None:
        """Save settings and close."""
        try:
            # Collect values from inputs
            self.settings.api.provider = self.query_one("#provider-select", Select).value
            self.settings.api.model = self.query_one("#model-input", Input).value.strip()
            self.settings.api.openai_key = self.query_one("#openai-key-input", Input).value.strip()
            self.settings.api.anthropic_key = self.query_one("#anthropic-key-input", Input).value.strip()
            self.settings.api.google_key = self.query_one("#google-key-input", Input).value.strip()
            self.settings.api.compatible_endpoint = self.query_one("#endpoint-input", Input).value.strip()

            # Parse numeric values
            temp_str = self.query_one("#temperature-input", Input).value.strip()
            max_tokens_str = self.query_one("#max-tokens-input", Input).value.strip()
            top_p_str = self.query_one("#top-p-input", Input).value.strip()

            try:
                self.settings.generation.temperature = float(temp_str)
                self.settings.generation.max_tokens = int(max_tokens_str)
                self.settings.generation.top_p = float(top_p_str)
            except ValueError:
                self.error_message = "Error: Invalid numeric values in generation settings"
                await self.refresh()
                return

            self.settings.user_name = self.query_one("#username-input", Input).value.strip()
            self.settings.theme = self.query_one("#theme-select", Select).value

            # Validate settings
            if not self.settings.api.model:
                self.error_message = "Error: Model name is required"
                await self.refresh()
                return

            if not (0.0 <= self.settings.generation.temperature <= 2.0):
                self.error_message = "Error: Temperature must be between 0.0 and 2.0"
                await self.refresh()
                return

            if not (0.0 <= self.settings.generation.top_p <= 1.0):
                self.error_message = "Error: Top P must be between 0.0 and 1.0"
                await self.refresh()
                return

            if self.settings.generation.max_tokens <= 0:
                self.error_message = "Error: Max tokens must be positive"
                await self.refresh()
                return

            # Save to file
            settings_path = get_settings_path(self.data_dir)
            save_settings(self.settings, settings_path)

            # Return updated settings
            self.dismiss(self.settings)

        except Exception as e:
            self.error_message = f"Error saving settings: {e}"
            await self.refresh()

    def action_cancel(self) -> None:
        """Cancel without saving."""
        self.dismiss(None)
