"""
Prompt Manager Screen.

This module provides a comprehensive UI for managing prompt configuration,
including prompt pieces, presets, and real-time preview.

Features:
- Visual prompt piece management (enable/disable, reorder)
- Preset loading and management
- Live prompt preview
- Priority and injection depth configuration
- System piece protection

Classes:
    PromptPieceItem: Widget displaying a prompt piece with controls
    PromptManagerScreen: Main prompt management interface
"""

from typing import Optional, Callable, List
from pathlib import Path
from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.containers import Container, Vertical, Horizontal, ScrollableContainer
from textual.widgets import (
    Static, ListView, ListItem, Label, Button,
    Select, TabbedContent, TabPane, Switch, Input
)
from textual.binding import Binding
from textual.reactive import reactive

from tavern_cli.prompt.manager import PromptManager, PromptManagerError
from tavern_cli.models.prompt_config import PromptPiece, InjectionDepth, PromptConfig
from tavern_cli.models.character import CharacterCard
from tavern_cli.models.message import Message
from tavern_cli.prompt.builder import PromptBuilder


class PromptPieceItem(ListItem):
    """
    List item for displaying a prompt piece with controls.

    Shows piece name, status, priority, injection depth, and toggle switch.
    """

    def __init__(
        self,
        piece: PromptPiece,
        on_toggle: Optional[Callable[[str], None]] = None
    ) -> None:
        """
        Initialize prompt piece item.

        Args:
            piece: PromptPiece to display
            on_toggle: Callback when piece is toggled
        """
        super().__init__()
        self.piece = piece
        self.on_toggle_callback = on_toggle

    def compose(self) -> ComposeResult:
        """Compose the list item content."""
        # Status indicator
        status = "●" if self.piece.enabled else "○"
        status_color = "green" if self.piece.enabled else "dim"

        # System piece marker
        system_marker = " [SYSTEM]" if self.piece.system_piece else ""

        # Build display string
        name_line = f"[{status_color}]{status}[/] {self.piece.name}{system_marker}"

        with Horizontal(classes="piece-row"):
            yield Static(name_line, markup=True, classes="piece-name")
            yield Static(
                f"Priority: {self.piece.priority}",
                classes="piece-priority"
            )
            yield Static(
                f"Depth: {self.piece.injection_depth.value}",
                classes="piece-depth"
            )
            if not self.piece.system_piece:
                # Only show toggle for non-system pieces
                yield Switch(
                    value=self.piece.enabled,
                    id=f"toggle-{self.piece.name}",
                    classes="piece-toggle"
                )


class PromptManagerScreen(ModalScreen):
    """
    Comprehensive prompt configuration manager.

    Features:
    - View and toggle prompt pieces
    - Load preset configurations
    - Preview assembled prompts
    - Manage injection priorities
    - Protected system pieces

    Bindings:
        Escape: Close without saving
        Ctrl+S: Save changes and close
        Tab: Switch between tabs

    Example:
        >>> def on_save():
        ...     print("Prompt configuration saved")
        >>> screen = PromptManagerScreen(
        ...     character=current_character,
        ...     sample_messages=chat_history[-5:],
        ...     on_save=on_save
        ... )
        >>> app.push_screen(screen)
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("ctrl+s", "save", "Save & Close", show=True),
    ]

    CSS = """
    PromptManagerScreen {
        align: center middle;
    }

    #prompt-manager-container {
        width: 95;
        height: 42;
        background: $panel;
        border: thick $primary;
        padding: 1 2;
    }

    #prompt-manager-title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    #content-area {
        height: 1fr;
        margin-bottom: 1;
    }

    /* Pieces list styles */
    #pieces-list {
        height: 1fr;
        border: solid $border;
        background: $surface;
    }

    .piece-row {
        height: auto;
        padding: 0 1;
    }

    .piece-name {
        width: 40;
    }

    .piece-priority {
        width: 15;
        color: $text-muted;
    }

    .piece-depth {
        width: 20;
        color: $text-muted;
    }

    .piece-toggle {
        width: auto;
    }

    PromptPieceItem:hover {
        background: $primary 20%;
    }

    /* Presets styles */
    #presets-grid {
        grid-size: 2 2;
        grid-gutter: 1;
        height: auto;
        margin-bottom: 2;
    }

    .preset-card {
        height: 8;
        border: solid $primary-background;
        padding: 1;
        background: $surface;
    }

    .preset-card:hover {
        border: solid $accent;
        background: $primary 10%;
    }

    .preset-name {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    .preset-description {
        color: $text-muted;
    }

    /* Preview styles */
    #preview-container {
        height: 1fr;
        border: solid $border;
        background: $surface;
        padding: 1;
    }

    #preview-content {
        height: 1fr;
    }

    .preview-section {
        margin-bottom: 1;
        border-left: thick $accent;
        padding-left: 1;
    }

    .preview-title {
        text-style: bold;
        color: $accent;
    }

    .preview-text {
        color: $text-muted;
    }

    /* Info section */
    .info-text {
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
    """

    def __init__(
        self,
        character: Optional[CharacterCard] = None,
        sample_messages: Optional[List[Message]] = None,
        on_save: Optional[Callable[[], None]] = None
    ) -> None:
        """
        Initialize prompt manager screen.

        Args:
            character: Current character (for preview)
            sample_messages: Sample messages (for preview)
            on_save: Callback function when configuration is saved
        """
        super().__init__()
        self.character = character
        self.sample_messages = sample_messages or []
        self.on_save_callback = on_save

        # Initialize prompt manager
        self.manager = PromptManager()
        try:
            self.manager.load_config()
        except PromptManagerError:
            # Create default if doesn't exist
            pass

        self.modified = False

    def compose(self) -> ComposeResult:
        """Compose the prompt manager UI."""
        with Container(id="prompt-manager-container"):
            yield Static("✎ Prompt Configuration Manager", id="prompt-manager-title")

            with TabbedContent(id="content-area"):
                # Tab 1: Prompt Pieces
                with TabPane("Prompt Pieces", id="pieces-tab"):
                    yield Static(
                        "Enable/disable prompt pieces. System pieces cannot be toggled.",
                        classes="info-text"
                    )

                    with Horizontal(classes="piece-row"):
                        yield Button(
                            "Refresh Preview",
                            id="refresh-preview-btn",
                            variant="primary"
                        )
                        yield Static(
                            f"Total pieces: {len(self.manager.config.pieces)}",
                            id="piece-count"
                        )

                    yield ListView(id="pieces-list")

                # Tab 2: Presets
                with TabPane("Presets", id="presets-tab"):
                    yield Static(
                        "Load preset prompt configurations:",
                        classes="info-text"
                    )

                    yield from self._build_presets_section()

                # Tab 3: Preview
                with TabPane("Preview", id="preview-tab"):
                    yield Static(
                        "Preview how your prompt will be assembled:",
                        classes="info-text"
                    )

                    with ScrollableContainer(id="preview-container"):
                        yield Static("", id="preview-content", markup=True)

            # Action buttons
            with Vertical(id="action-buttons"):
                with Horizontal(id="button-row"):
                    yield Button(
                        "Reset to Default",
                        id="reset-btn",
                        variant="default"
                    )
                    yield Button(
                        "Save & Close",
                        id="save-btn",
                        variant="success"
                    )
                    yield Button(
                        "Cancel",
                        id="cancel-btn",
                        variant="default"
                    )

                yield Static("", id="status-message")

    def _build_presets_section(self) -> ComposeResult:
        """Build the presets selection section."""
        presets = [
            {
                "name": "default",
                "title": "Default",
                "description": "Balanced configuration with all standard pieces enabled"
            },
            {
                "name": "minimal",
                "title": "Minimal",
                "description": "Only essential pieces for basic conversation"
            },
            {
                "name": "detailed",
                "title": "Detailed",
                "description": "Maximum context with all pieces enabled"
            },
            {
                "name": "roleplay",
                "title": "Roleplay",
                "description": "Optimized for immersive roleplay scenarios"
            }
        ]

        with Container(id="presets-container"):
            for preset in presets:
                yield Button(
                    f"{preset['title']}\n{preset['description']}",
                    id=f"preset-{preset['name']}",
                    classes="preset-card"
                )

    def on_mount(self) -> None:
        """Called when screen is mounted."""
        # Populate pieces list
        self._update_pieces_list()

        # Generate initial preview if we have character
        if self.character:
            self._update_preview()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save-btn":
            await self.action_save()
        elif event.button.id == "cancel-btn":
            self.action_cancel()
        elif event.button.id == "reset-btn":
            await self._reset_to_default()
        elif event.button.id == "refresh-preview-btn":
            self._update_preview()
        elif event.button.id and event.button.id.startswith("preset-"):
            preset_name = event.button.id.replace("preset-", "")
            await self._load_preset(preset_name)

    async def on_switch_changed(self, event: Switch.Changed) -> None:
        """Handle switch toggle events."""
        if event.switch.id and event.switch.id.startswith("toggle-"):
            piece_name = event.switch.id.replace("toggle-", "")
            await self._toggle_piece(piece_name)

    async def _toggle_piece(self, piece_name: str) -> None:
        """
        Toggle a prompt piece on/off.

        Args:
            piece_name: Name of piece to toggle
        """
        try:
            if self.manager.toggle_piece(piece_name):
                self.modified = True
                piece = self.manager.get_piece(piece_name)
                status = "enabled" if piece.enabled else "disabled"
                self._update_status(f"'{piece_name}' {status}", "success")

                # Update preview
                if self.character:
                    self._update_preview()
            else:
                self._update_status(f"Cannot toggle system piece '{piece_name}'", "error")

        except Exception as e:
            self._update_status(f"Error toggling piece: {e}", "error")

    async def _load_preset(self, preset_name: str) -> None:
        """
        Load a preset configuration.

        Args:
            preset_name: Name of preset to load
        """
        try:
            self.manager.load_preset(preset_name)
            self.modified = True

            # Refresh pieces list
            self._update_pieces_list()

            # Update preview
            if self.character:
                self._update_preview()

            self._update_status(f"Loaded '{preset_name}' preset", "success")

        except PromptManagerError as e:
            self._update_status(f"Error loading preset: {e}", "error")
        except Exception as e:
            self._update_status(f"Unexpected error: {e}", "error")

    async def _reset_to_default(self) -> None:
        """Reset configuration to default."""
        try:
            self.manager.load_preset("default")
            self.modified = True

            # Refresh pieces list
            self._update_pieces_list()

            # Update preview
            if self.character:
                self._update_preview()

            self._update_status("Reset to default configuration", "success")

        except Exception as e:
            self._update_status(f"Error resetting: {e}", "error")

    def _update_pieces_list(self) -> None:
        """Update the prompt pieces list display."""
        pieces_list = self.query_one("#pieces-list", ListView)
        pieces_list.clear()

        if not self.manager.config.pieces:
            pieces_list.append(
                ListItem(Static("No prompt pieces configured", classes="info-text"))
            )
            return

        # Add pieces sorted by priority
        sorted_pieces = sorted(
            self.manager.config.pieces,
            key=lambda p: (-p.priority, p.name)
        )

        for piece in sorted_pieces:
            item = PromptPieceItem(piece, on_toggle=self._toggle_piece)
            pieces_list.append(item)

        # Update count
        count_widget = self.query_one("#piece-count", Static)
        enabled_count = sum(1 for p in self.manager.config.pieces if p.enabled)
        count_widget.update(
            f"Total: {len(self.manager.config.pieces)} | "
            f"Enabled: {enabled_count}"
        )

    def _update_preview(self) -> None:
        """Update the prompt preview."""
        if not self.character:
            preview = self.query_one("#preview-content", Static)
            preview.update("[dim]No character loaded - preview unavailable[/]")
            return

        try:
            # Build prompt using current configuration
            # Note: PromptBuilder doesn't support prompt_config directly
            # For now, just show a basic preview with the character
            builder = PromptBuilder(
                character=self.character,
                user_name="User"
            )

            messages = builder.build_messages(self.sample_messages)

            # Format preview
            preview_lines = []

            preview_lines.append("[bold cyan]═══ Assembled Prompt ═══[/]\n")

            for i, msg in enumerate(messages, 1):
                role = msg.get("role", "unknown")
                content = msg.get("content", "")

                # Truncate very long content
                if len(content) > 500:
                    content = content[:500] + "\n... [truncated]"

                role_color = {
                    "system": "yellow",
                    "user": "green",
                    "assistant": "blue"
                }.get(role, "white")

                preview_lines.append(f"\n[bold {role_color}]━━━ Message {i}: {role.upper()} ━━━[/]")
                preview_lines.append(f"[dim]{content}[/]\n")

            preview_lines.append(f"\n[bold cyan]═══ Total Messages: {len(messages)} ═══[/]")

            preview = self.query_one("#preview-content", Static)
            preview.update("\n".join(preview_lines))

        except Exception as e:
            preview = self.query_one("#preview-content", Static)
            preview.update(f"[red]Error generating preview: {e}[/]")

    async def action_save(self) -> None:
        """Save configuration and close."""
        try:
            if self.modified:
                self.manager.save_config()
                self._update_status("Configuration saved", "success")

                if self.on_save_callback:
                    self.on_save_callback()

            self.dismiss(True)

        except Exception as e:
            self._update_status(f"Error saving configuration: {e}", "error")

    def action_cancel(self) -> None:
        """Cancel and close without saving."""
        if self.modified:
            # Could add confirmation dialog here
            pass

        self.dismiss(False)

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
