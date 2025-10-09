"""
Model selection screen.

This module provides a TUI for selecting AI models from dynamically
fetched lists. Supports fuzzy search and displays model metadata.

Classes:
    ModelSelector: Modal screen for model selection
"""

from typing import List, Optional, Callable
from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Static, Input, ListView, ListItem, Label, Button
from textual.binding import Binding
from tavern_cli.models.model_info import ModelInfo


class ModelListItem(ListItem):
    """
    List item for displaying a model.

    Shows model name, ID, and context length in a formatted layout.
    """

    def __init__(self, model: ModelInfo, is_current: bool = False):
        """
        Initialize model list item.

        Args:
            model: ModelInfo to display
            is_current: Whether this is the currently selected model
        """
        super().__init__()
        self.model = model
        self.is_current = is_current

    def compose(self) -> ComposeResult:
        """Compose the list item content."""
        # Format: "> Model Name                    (128,000 tokens)"
        #         "  model-id-here"
        prefix = "> " if self.is_current else "  "
        name_line = f"{prefix}{self.model.name}"
        context_info = f"({self.model.context_length:,} tokens)"

        # Main line with name and context
        yield Static(f"{name_line:<50} {context_info}", classes="model-name")

        # ID line (smaller, dimmed)
        yield Static(f"  {self.model.id}", classes="model-id")


class ModelSelector(ModalScreen):
    """
    Modal screen for selecting an AI model.

    Displays a searchable list of models fetched from the provider API.
    Supports fuzzy search filtering and shows model metadata.

    Bindings:
        Enter: Select highlighted model
        Escape: Cancel selection
        /: Focus search input

    Example:
        >>> def on_model_selected(model):
        ...     print(f"Selected: {model.name}")
        >>> screen = ModelSelector(
        ...     models=model_list,
        ...     current_model_id="gpt-4",
        ...     on_select=on_model_selected
        ... )
        >>> app.push_screen(screen)
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("enter", "select", "Select", show=True),
        Binding("/", "focus_search", "Search", show=True),
    ]

    CSS = """
    ModelSelector {
        align: center middle;
    }

    #selector-container {
        width: 80;
        height: 30;
        background: $panel;
        border: thick $primary;
        padding: 1 2;
    }

    #selector-title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }

    #search-container {
        height: 3;
        margin-bottom: 1;
    }

    #search-input {
        width: 1fr;
    }

    #model-list {
        height: 1fr;
        border: solid $border;
        margin-bottom: 1;
    }

    .model-name {
        color: $text;
    }

    .model-id {
        color: $text-muted;
        text-style: italic;
    }

    ModelListItem:hover {
        background: $primary 20%;
    }

    #button-row {
        height: 3;
        align: center middle;
    }

    #loading-message {
        text-align: center;
        color: $text-muted;
        margin: 2;
    }

    #error-message {
        text-align: center;
        color: $error;
        margin: 2;
    }
    """

    def __init__(
        self,
        models: List[ModelInfo],
        current_model_id: Optional[str] = None,
        provider: str = "",
        on_select: Optional[Callable[[ModelInfo], None]] = None
    ):
        """
        Initialize model selector.

        Args:
            models: List of available models
            current_model_id: ID of currently selected model (for highlighting)
            provider: Provider name (for display)
            on_select: Callback function when model is selected
        """
        super().__init__()
        self.all_models = models
        self.filtered_models = models
        self.current_model_id = current_model_id
        self.provider = provider
        self.on_select = on_select
        self.selected_model: Optional[ModelInfo] = None

    def compose(self) -> ComposeResult:
        """Compose the model selector UI."""
        with Container(id="selector-container"):
            yield Static(
                f"Select Model - {self.provider.title()}" if self.provider else "Select Model",
                id="selector-title"
            )

            # Search box
            with Horizontal(id="search-container"):
                yield Label("Search:")
                yield Input(placeholder="Filter models...", id="search-input")

            # Model list
            model_list = ListView(id="model-list")
            yield model_list

            # Buttons
            with Horizontal(id="button-row"):
                yield Button("Select", variant="primary", id="select-button")
                yield Button("Cancel", variant="default", id="cancel-button")

    def on_mount(self) -> None:
        """Called when screen is mounted."""
        # Populate initial model list
        self._update_model_list()

        # Focus the list
        self.query_one(ListView).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle search input changes."""
        if event.input.id == "search-input":
            self._filter_models(event.value)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle model selection from list."""
        if isinstance(event.item, ModelListItem):
            self.selected_model = event.item.model
            self.action_select()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "select-button":
            self.action_select()
        elif event.button.id == "cancel-button":
            self.action_cancel()

    def action_select(self) -> None:
        """Select the currently highlighted model."""
        # Get highlighted item from list
        model_list = self.query_one(ListView)
        if model_list.highlighted_child and isinstance(model_list.highlighted_child, ModelListItem):
            self.selected_model = model_list.highlighted_child.model

        if self.selected_model and self.on_select:
            self.on_select(self.selected_model)

        self.dismiss(self.selected_model)

    def action_cancel(self) -> None:
        """Cancel model selection."""
        self.dismiss(None)

    def action_focus_search(self) -> None:
        """Focus the search input."""
        self.query_one("#search-input", Input).focus()

    def _filter_models(self, query: str) -> None:
        """
        Filter models based on search query.

        Args:
            query: Search string (case-insensitive, matches name or ID)
        """
        query = query.lower().strip()

        if not query:
            self.filtered_models = self.all_models
        else:
            self.filtered_models = [
                model for model in self.all_models
                if query in model.name.lower() or query in model.id.lower()
            ]

        self._update_model_list()

    def _update_model_list(self) -> None:
        """Update the model list display with filtered models."""
        model_list = self.query_one(ListView)
        model_list.clear()

        if not self.filtered_models:
            # No models match filter
            model_list.append(ListItem(Static("No models found", id="loading-message")))
            return

        # Add filtered models
        for model in self.filtered_models:
            is_current = model.id == self.current_model_id
            model_list.append(ModelListItem(model, is_current=is_current))
