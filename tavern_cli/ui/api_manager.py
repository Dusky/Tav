"""
API and Model Management Screen.

This module provides a comprehensive UI for managing AI providers, models,
and API configurations. Features include:
- Provider selection and switching
- Model browsing and selection
- API key configuration
- Endpoint configuration for compatible mode
- Model refresh and caching
- Test connectivity

Classes:
    APIManagerScreen: Main API/model management interface
    ProviderCard: Widget displaying provider information
    ModelListWidget: Widget displaying available models
"""

from typing import Optional, Callable, List
from pathlib import Path
from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.containers import Container, Vertical, Horizontal, ScrollableContainer
from textual.widgets import (
    Static, Input, ListView, ListItem, Label, Button,
    Select, TabbedContent, TabPane, LoadingIndicator
)
from textual.binding import Binding
from textual.reactive import reactive

from tavern_cli.storage.config import AppSettings, save_settings, get_settings_path
from tavern_cli.api.factory import get_available_providers, create_provider
from tavern_cli.api.model_fetcher import fetch_models
from tavern_cli.api.model_cache import get_global_cache
from tavern_cli.models.model_info import ModelInfo


class ModelListItem(ListItem):
    """
    List item for displaying a model with full metadata.

    Shows model name, ID, context length, and availability indicator.
    """

    def __init__(
        self,
        model: ModelInfo,
        is_current: bool = False,
        is_available: bool = True
    ) -> None:
        """
        Initialize model list item.

        Args:
            model: ModelInfo to display
            is_current: Whether this is the currently selected model
            is_available: Whether this model is currently available
        """
        super().__init__()
        self.model = model
        self.is_current = is_current
        self.is_available = is_available

    def compose(self) -> ComposeResult:
        """Compose the list item content."""
        prefix = "● " if self.is_current else "  "
        status = "" if self.is_available else " [unavailable]"

        # Format model name with status
        name_line = f"{prefix}{self.model.name}{status}"
        context_info = f"({self.model.context_length:,} tokens)"

        # Main line with name and context
        yield Static(
            f"{name_line:<55} {context_info}",
            classes="model-name" + (" current" if self.is_current else "")
        )

        # ID line (smaller, dimmed)
        yield Static(f"  {self.model.id}", classes="model-id")


class ProviderCard(Static):
    """
    Widget displaying provider information and status.

    Shows provider name, current model, API key status, and quick actions.
    """

    def __init__(
        self,
        provider_name: str,
        is_current: bool = False,
        has_api_key: bool = False,
        current_model: Optional[str] = None
    ) -> None:
        """
        Initialize provider card.

        Args:
            provider_name: Name of the provider (openai, anthropic, etc.)
            is_current: Whether this is the currently active provider
            has_api_key: Whether an API key is configured
            current_model: Currently selected model ID
        """
        super().__init__()
        self.provider_name = provider_name
        self.is_current = is_current
        self.has_api_key = has_api_key
        self.current_model = current_model

    def compose(self) -> ComposeResult:
        """Compose the provider card content."""
        status_symbol = "●" if self.is_current else "○"
        key_symbol = "🔑" if self.has_api_key else "❌"

        # Use shorter display names for better layout
        display_names = {
            "openai": "OpenAI",
            "anthropic": "Anthropic",
            "google": "Google",
            "deepseek": "DeepSeek",
            "compatible": "Compatible"
        }
        display_name = display_names.get(self.provider_name, self.provider_name.upper())

        yield Static(
            f"{status_symbol} {display_name}",
            classes="provider-name" + (" active" if self.is_current else "")
        )

        if self.current_model:
            yield Static(f"  Model: {self.current_model}", classes="provider-model")

        yield Static(f"  API Key: {key_symbol}", classes="provider-key")


class APIManagerScreen(ModalScreen):
    """
    Comprehensive API and model management screen.

    Features:
    - Provider selection with status display
    - Model browsing and selection per provider
    - API key configuration
    - Custom endpoint configuration
    - Model cache refresh
    - Connection testing

    Bindings:
        Escape: Close without saving
        Ctrl+S: Save changes and close
        Tab: Switch between tabs

    Example:
        >>> def on_save(settings):
        ...     print(f"Updated provider: {settings.api.provider}")
        >>> screen = APIManagerScreen(
        ...     settings=app_settings,
        ...     data_dir=Path.home() / ".tav",
        ...     on_save=on_save
        ... )
        >>> app.push_screen(screen)
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("ctrl+s", "save", "Save & Close", show=True),
    ]

    CSS = """
    APIManagerScreen {
        align: center middle;
    }

    #api-manager-container {
        width: 95;
        height: 40;
        background: $panel;
        border: thick $primary;
        padding: 1 2;
    }

    #api-manager-title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    #content-area {
        height: 1fr;
        margin-bottom: 1;
    }

    /* Provider selection styles */
    #provider-scroll {
        height: 1fr;
        border: solid $border;
        background: $surface;
    }

    #provider-grid {
        grid-size: 2 3;
        grid-gutter: 1;
        height: auto;
        min-height: 18;
        margin-bottom: 1;
    }

    ProviderCard {
        height: 5;
        border: solid $primary-background;
        padding: 1;
        background: $surface;
        overflow: hidden;
    }

    ProviderCard:hover {
        border: solid $accent;
        background: $primary 10%;
    }

    ProviderCard.active {
        border: solid $success;
        background: $success 20%;
    }

    .provider-name {
        text-style: bold;
        color: $text;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .provider-name.active {
        color: $success;
    }

    .provider-model {
        color: $text-muted;
    }

    .provider-key {
        color: $text-muted;
    }

    /* Model list styles */
    #model-list-container {
        height: 1fr;
        border: solid $border;
        background: $surface;
    }

    #model-list {
        height: 1fr;
    }

    #model-list-header {
        background: $primary-background;
        padding: 0 1;
        text-style: bold;
    }

    .model-name {
        color: $text;
    }

    .model-name.current {
        color: $success;
        text-style: bold;
    }

    .model-id {
        color: $text-muted;
        text-style: italic;
    }

    ModelListItem:hover {
        background: $primary 20%;
    }

    /* Configuration styles */
    .config-section {
        margin-bottom: 2;
    }

    .config-label {
        width: 20;
        content-align: left middle;
        color: $text;
    }

    .config-input {
        width: 1fr;
    }

    .config-row {
        height: auto;
        margin-bottom: 1;
    }

    .section-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    .help-text {
        color: $text-muted;
        margin-bottom: 1;
    }

    /* Action buttons */
    #action-buttons {
        height: auto;
        margin-top: 1;
    }

    #button-row {
        height: 3;
        align: center middle;
    }

    Button {
        margin: 0 1;
    }

    #status-message {
        text-align: center;
        margin-top: 1;
        height: 3;
    }

    .status-info {
        color: $accent;
    }

    .status-success {
        color: $success;
    }

    .status-error {
        color: $error;
    }

    /* Loading indicator */
    #loading {
        align: center middle;
        height: 1fr;
    }
    """

    def __init__(
        self,
        settings: AppSettings,
        data_dir: Path,
        on_save: Optional[Callable[[AppSettings], None]] = None
    ) -> None:
        """
        Initialize API manager screen.

        Args:
            settings: Current application settings
            data_dir: Data directory for saving settings
            on_save: Callback function when settings are saved
        """
        super().__init__()
        self.settings = settings.model_copy(deep=True)  # Work on a copy
        self.original_settings = settings
        self.data_dir = data_dir
        self.on_save_callback = on_save

        # State
        self.available_models: List[ModelInfo] = []
        self.loading_models = False
        self.selected_provider: Optional[str] = None
        self.status_message = ""

    def compose(self) -> ComposeResult:
        """Compose the API manager UI."""
        with Container(id="api-manager-container"):
            yield Static("⚙ API & Model Manager", id="api-manager-title")

            with TabbedContent(id="content-area"):
                # Tab 1: Provider Selection
                with TabPane("Providers", id="providers-tab"):
                    yield Static(
                        "Select your AI provider:",
                        classes="section-title"
                    )
                    with ScrollableContainer(id="provider-scroll"):
                        yield from self._build_provider_grid()

                # Tab 2: Models
                with TabPane("Models", id="models-tab"):
                    yield Static(
                        "Browse and select models:",
                        classes="section-title"
                    )

                    with Horizontal(classes="config-row"):
                        yield Label("Provider:", classes="config-label")
                        yield Static(
                            self.settings.api.provider.upper(),
                            id="current-provider-label"
                        )
                        yield Button("Refresh Models", id="refresh-models-btn", variant="primary")

                    with Container(id="model-list-container"):
                        yield Static(
                            f"Available Models (0)",
                            id="model-list-header"
                        )
                        yield ListView(id="model-list")

                # Tab 3: Configuration
                with TabPane("Configuration", id="config-tab"):
                    with ScrollableContainer(id="config-scroll"):
                        yield from self._build_config_section()

            # Action buttons
            with Vertical(id="action-buttons"):
                with Horizontal(id="button-row"):
                    yield Button("Test Connection", id="test-btn", variant="default")
                    yield Button("Save & Close", id="save-btn", variant="success")
                    yield Button("Cancel", id="cancel-btn", variant="default")

                yield Static("", id="status-message")

    def _build_provider_grid(self) -> ComposeResult:
        """Build the provider selection grid."""
        providers = ["openai", "anthropic", "google", "deepseek", "compatible"]

        with Container(id="provider-grid") as grid:
            for provider in providers:
                is_current = provider == self.settings.api.provider
                has_key = self._check_api_key(provider)
                current_model = self.settings.api.model if is_current else None

                card = ProviderCard(
                    provider_name=provider,
                    is_current=is_current,
                    has_api_key=has_key,
                    current_model=current_model
                )
                card.add_class("provider-card")
                if is_current:
                    card.add_class("active")
                yield card

    def _build_config_section(self) -> ComposeResult:
        """Build the configuration section."""
        # API Keys section
        yield Static("API Keys", classes="section-title")
        yield Static(
            "Configure API keys for each provider (or use environment variables)",
            classes="help-text"
        )

        # OpenAI
        with Horizontal(classes="config-row"):
            yield Label("OpenAI Key:", classes="config-label")
            yield Input(
                value=self._mask_key(self.settings.api.openai_key),
                placeholder="sk-...",
                id="openai-key-input",
                classes="config-input",
                password=True
            )

        # Anthropic
        with Horizontal(classes="config-row"):
            yield Label("Anthropic Key:", classes="config-label")
            yield Input(
                value=self._mask_key(self.settings.api.anthropic_key),
                placeholder="sk-ant-...",
                id="anthropic-key-input",
                classes="config-input",
                password=True
            )

        # Google
        with Horizontal(classes="config-row"):
            yield Label("Google Key:", classes="config-label")
            yield Input(
                value=self._mask_key(self.settings.api.google_key),
                placeholder="AIza...",
                id="google-key-input",
                classes="config-input",
                password=True
            )

        # DeepSeek
        with Horizontal(classes="config-row"):
            yield Label("DeepSeek Key:", classes="config-label")
            yield Input(
                value=self._mask_key(self.settings.api.deepseek_key),
                placeholder="sk-...",
                id="deepseek-key-input",
                classes="config-input",
                password=True
            )

        # Endpoints section
        yield Static("Endpoints", classes="section-title")

        # Note: OpenAI endpoint is always https://api.openai.com/v1
        # No need to configure it

        # Compatible endpoint
        with Horizontal(classes="config-row"):
            yield Label("Compatible Endpoint:", classes="config-label")
            yield Input(
                value=self.settings.api.compatible_endpoint or "",
                placeholder="http://localhost:8000/v1",
                id="compatible-endpoint-input",
                classes="config-input"
            )

        # Compatible API key
        with Horizontal(classes="config-row"):
            yield Label("Compatible Key:", classes="config-label")
            yield Input(
                value=self._mask_key(self.settings.api.compatible_key),
                placeholder="Optional for local servers",
                id="compatible-key-input",
                classes="config-input",
                password=True
            )

    def on_mount(self) -> None:
        """Called when screen is mounted."""
        # Load initial models for current provider
        self.call_after_refresh(self._load_models)

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save-btn":
            await self.action_save()
        elif event.button.id == "cancel-btn":
            self.action_cancel()
        elif event.button.id == "test-btn":
            await self._test_connection()
        elif event.button.id == "refresh-models-btn":
            await self._load_models(force_refresh=True)

    async def on_click(self, event) -> None:
        """Handle clicks on provider cards."""
        # Check if click was on a provider card
        if event.widget.__class__.__name__ == "ProviderCard":
            provider_card = event.widget
            provider = provider_card.provider_name
            await self._switch_provider(provider)

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle model selection from list."""
        if event.list_view.id == "model-list" and isinstance(event.item, ModelListItem):
            # Update selected model in settings
            self.settings.api.model = event.item.model.id

            # Update UI
            await self._load_models()
            self._update_status(f"Selected model: {event.item.model.name}", "success")

    async def action_save(self) -> None:
        """Save settings and close."""
        try:
            # Update settings from inputs
            self._update_settings_from_inputs()

            # Note: We don't validate API keys here because:
            # - Users might use environment variables
            # - Some providers might not need keys
            # - Compatible mode is flexible
            # API key validation happens at request time instead

            # Save to file
            config_path = get_settings_path(self.data_dir)
            save_settings(self.settings, config_path)

            # Call callback
            if self.on_save_callback:
                self.on_save_callback(self.settings)

            # Show success notification
            if hasattr(self.app, 'notify'):
                self.app.notify("Settings saved successfully", severity="information")

            self.dismiss(self.settings)

        except Exception as e:
            self._update_status(f"Error saving settings: {e}", "error")

    def action_cancel(self) -> None:
        """Cancel and close without saving."""
        self.dismiss(None)

    async def _switch_provider(self, provider: str) -> None:
        """
        Switch to a different provider.

        Args:
            provider: Provider name to switch to
        """
        if provider == self.settings.api.provider:
            return

        self.settings.api.provider = provider

        # Update provider cards
        await self._rebuild_provider_grid()

        # Update current provider label
        label = self.query_one("#current-provider-label", Static)
        label.update(provider.upper())

        # Load models for new provider
        await self._load_models()

        self._update_status(f"Switched to {provider.upper()}", "info")

    async def _load_models(self, force_refresh: bool = False) -> None:
        """
        Load available models for current provider.

        Args:
            force_refresh: Force refresh from API instead of using cache
        """
        if self.loading_models:
            return

        self.loading_models = True
        self._update_status("Loading models...", "info")

        try:
            # Get API key for provider
            api_key = self.settings.api.get_api_key()

            # Get endpoint
            endpoint = None
            if self.settings.api.provider == "compatible":
                endpoint = self.settings.api.compatible_endpoint
            elif self.settings.api.provider == "openai":
                endpoint = self.settings.api.endpoint

            # Check cache first unless force refresh
            cache = get_global_cache()
            if not force_refresh:
                cached = cache.get_models(self.settings.api.provider, api_key, endpoint)
                if cached:
                    self.available_models = cached
                    await self._update_model_list()
                    self._update_status(
                        f"Loaded {len(self.available_models)} models (cached)",
                        "success"
                    )
                    self.loading_models = False
                    return

            # Fetch models from API
            self.available_models = await fetch_models(
                self.settings.api.provider,
                api_key=api_key,
                endpoint=endpoint
            )

            # Cache the results
            cache.set_models(self.settings.api.provider, self.available_models, api_key, endpoint)

            # Update model list
            await self._update_model_list()

            self._update_status(
                f"Loaded {len(self.available_models)} models",
                "success"
            )

        except Exception as e:
            self.available_models = []
            await self._update_model_list()
            self._update_status(f"Error loading models: {e}", "error")

        finally:
            self.loading_models = False

    async def _update_model_list(self) -> None:
        """Update the model list display."""
        model_list = self.query_one("#model-list", ListView)
        model_list.clear()

        # Update header
        header = self.query_one("#model-list-header", Static)
        header.update(f"Available Models ({len(self.available_models)})")

        if not self.available_models:
            model_list.append(
                ListItem(Static("No models available", classes="help-text"))
            )
            return

        # Add models
        for model in self.available_models:
            is_current = model.id == self.settings.api.model
            item = ModelListItem(model, is_current=is_current)
            model_list.append(item)

    async def _rebuild_provider_grid(self) -> None:
        """Rebuild the provider grid with updated state."""
        grid = self.query_one("#provider-grid")
        await grid.remove_children()

        providers = ["openai", "anthropic", "google", "deepseek", "compatible"]

        for provider in providers:
            is_current = provider == self.settings.api.provider
            has_key = self._check_api_key(provider)
            current_model = self.settings.api.model if is_current else None

            card = ProviderCard(
                provider_name=provider,
                is_current=is_current,
                has_api_key=has_key,
                current_model=current_model
            )
            card.add_class("provider-card")
            if is_current:
                card.add_class("active")

            await grid.mount(card)

    async def _test_connection(self) -> None:
        """Test connection to current provider."""
        self._update_status("Testing connection...", "info")

        try:
            # Update settings from inputs first
            self._update_settings_from_inputs()

            # Try to create provider
            provider = create_provider(self.settings.api, self.settings.generation)

            # Try to fetch models
            api_key = self.settings.api.get_api_key()
            endpoint = None
            if self.settings.api.provider == "compatible":
                endpoint = self.settings.api.compatible_endpoint
            elif self.settings.api.provider == "openai":
                endpoint = self.settings.api.endpoint

            models = await fetch_models(
                self.settings.api.provider,
                api_key=api_key,
                endpoint=endpoint
            )

            self._update_status(
                f"✓ Connection successful! Found {len(models)} models.",
                "success"
            )

        except Exception as e:
            self._update_status(f"✗ Connection failed: {e}", "error")

    def _update_settings_from_inputs(self) -> None:
        """Update settings object from input fields."""
        # API Keys
        openai_key = self.query_one("#openai-key-input", Input).value
        if openai_key and not openai_key.startswith("***"):
            self.settings.api.openai_key = openai_key

        anthropic_key = self.query_one("#anthropic-key-input", Input).value
        if anthropic_key and not anthropic_key.startswith("***"):
            self.settings.api.anthropic_key = anthropic_key

        google_key = self.query_one("#google-key-input", Input).value
        if google_key and not google_key.startswith("***"):
            self.settings.api.google_key = google_key

        deepseek_key = self.query_one("#deepseek-key-input", Input).value
        if deepseek_key and not deepseek_key.startswith("***"):
            self.settings.api.deepseek_key = deepseek_key

        compatible_key = self.query_one("#compatible-key-input", Input).value
        if compatible_key and not compatible_key.startswith("***"):
            self.settings.api.compatible_key = compatible_key

        # Endpoints
        # Note: OpenAI endpoint is hardcoded to https://api.openai.com/v1
        # Only compatible endpoint is configurable
        compatible_endpoint = self.query_one("#compatible-endpoint-input", Input).value
        if compatible_endpoint:
            # Ensure endpoint ends with /v1 for OpenAI compatibility
            if not compatible_endpoint.endswith('/v1'):
                compatible_endpoint = compatible_endpoint.rstrip('/') + '/v1'
            self.settings.api.compatible_endpoint = compatible_endpoint

    def _check_api_key(self, provider: str) -> bool:
        """
        Check if API key is configured for provider.

        Args:
            provider: Provider name to check

        Returns:
            True if API key is configured
        """
        if provider == "openai":
            return bool(self.settings.api.openai_key)
        elif provider == "anthropic":
            return bool(self.settings.api.anthropic_key)
        elif provider == "google":
            return bool(self.settings.api.google_key)
        elif provider == "deepseek":
            return bool(self.settings.api.deepseek_key)
        elif provider == "compatible":
            return True  # Compatible doesn't always need a key
        return False

    def _mask_key(self, key: Optional[str]) -> str:
        """
        Mask API key for display.

        Args:
            key: API key to mask

        Returns:
            Masked key string
        """
        if not key:
            return ""
        if len(key) < 8:
            return "***"
        return f"***{key[-4:]}"

    def _update_status(self, message: str, status_type: str = "info") -> None:
        """
        Update status message display.

        Args:
            message: Status message to display
            status_type: Type of status (info, success, error)
        """
        status_widget = self.query_one("#status-message", Static)
        status_widget.update(message)

        # Remove all status classes
        status_widget.remove_class("status-info")
        status_widget.remove_class("status-success")
        status_widget.remove_class("status-error")

        # Add appropriate class
        status_widget.add_class(f"status-{status_type}")
