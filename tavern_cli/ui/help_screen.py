"""
Help screen overlay showing keybindings and commands.

This module provides a modal help screen that displays all available
keyboard shortcuts and slash commands, organized by category.
"""

from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.containers import Container, VerticalScroll
from textual.widgets import Static
from textual.binding import Binding


class HelpScreen(ModalScreen):
    """
    Modal help overlay showing all keybindings and commands.

    Displays comprehensive help information including:
    - Keyboard shortcuts
    - Slash commands
    - Navigation tips

    Press F1 to show, Esc to dismiss.
    """

    BINDINGS = [
        Binding("escape", "dismiss", "Close", show=False),
        Binding("q", "dismiss", "Close", show=False),
    ]

    CSS = """
    HelpScreen {
        align: center middle;
    }

    #help-container {
        width: 90;
        height: auto;
        max-height: 90%;
        background: $panel;
        border: thick $primary;
        padding: 1 2;
    }

    #help-title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    #help-content {
        height: auto;
        max-height: 35;
    }

    .help-section {
        margin-bottom: 1;
    }

    .section-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 0;
    }

    .help-item {
        padding-left: 2;
    }

    .key {
        color: $success;
        text-style: bold;
    }

    .command {
        color: $warning;
        text-style: bold;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the help screen layout."""
        with Container(id="help-container"):
            yield Static("Tav - Keyboard Shortcuts & Commands", id="help-title")

            with VerticalScroll(id="help-content"):
                # Navigation section
                yield Static("Navigation", classes="section-title")
                yield Static("  [key]Enter[/]         Send message", classes="help-item", markup=True)
                yield Static("  [key]Ctrl+C[/]        Quit application", classes="help-item", markup=True)
                yield Static("  [key]F1[/]            Show this help screen", classes="help-item", markup=True)
                yield Static("  [key]F2[/]            Open API & Model Manager", classes="help-item", markup=True)
                yield Static("  [key]F3[/]            Open Prompt Manager", classes="help-item", markup=True)
                yield Static("", classes="help-section")

                # Swipes section
                yield Static("Swipes (Alternative Responses)", classes="section-title")
                yield Static("  [key]Ctrl+R[/]        Regenerate last AI response", classes="help-item", markup=True)
                yield Static("  [key]Left Arrow[/]    Previous swipe", classes="help-item", markup=True)
                yield Static("  [key]Right Arrow[/]   Next swipe", classes="help-item", markup=True)
                yield Static("  [key]Ctrl+N[/]        Generate new swipe", classes="help-item", markup=True)
                yield Static("", classes="help-section")

                # Slash commands - Provider
                yield Static("Slash Commands: Provider Management", classes="section-title")
                yield Static("  [command]/api[/]                Open API & Model Manager (same as F2)", classes="help-item", markup=True)
                yield Static("  [command]/provider <name>[/]    Switch AI provider", classes="help-item", markup=True)
                yield Static("  [command]/model <name>[/]       Switch model", classes="help-item", markup=True)
                yield Static("  [command]/endpoint <url>[/]     Set custom endpoint", classes="help-item", markup=True)
                yield Static("  [command]/providers[/]          List available providers", classes="help-item", markup=True)
                yield Static("  [command]/models[/]             List models for current provider", classes="help-item", markup=True)
                yield Static("", classes="help-section")

                # Slash commands - Chat
                yield Static("Slash Commands: Chat Management", classes="section-title")
                yield Static("  [command]/regen[/]              Regenerate last AI response (new swipe)", classes="help-item", markup=True)
                yield Static("  [command]/retry[/]              Retry last response (same swipe)", classes="help-item", markup=True)
                yield Static("  [command]/clear[/]              Start fresh chat", classes="help-item", markup=True)
                yield Static("  [command]/export [format][/]    Export chat (markdown/txt/json)", classes="help-item", markup=True)
                yield Static("  [command]/stats[/]              Show token usage statistics", classes="help-item", markup=True)
                yield Static("", classes="help-section")

                # Slash commands - Prompt
                yield Static("Slash Commands: Prompt Management", classes="section-title")
                yield Static("  [command]/prompts[/]            Open Prompt Manager (same as F3)", classes="help-item", markup=True)
                yield Static("  [command]/prompts list[/]       List all prompt pieces", classes="help-item", markup=True)
                yield Static("  [command]/prompts toggle <name>[/] Toggle piece on/off", classes="help-item", markup=True)
                yield Static("  [command]/prompts preset <name>[/] Load preset configuration", classes="help-item", markup=True)
                yield Static("  [command]/preview[/]            Preview assembled prompt", classes="help-item", markup=True)
                yield Static("", classes="help-section")

                # Status bar
                yield Static("Status Bar Information", classes="section-title")
                yield Static("  Provider | Model     Current AI provider and model", classes="help-item")
                yield Static("  Tokens (X/Y %)       Token usage (green < 50%, yellow < 80%, red > 80%)", classes="help-item")
                yield Static("  WI: X                Active lorebook entries", classes="help-item")
                yield Static("  Swipe: X/Y           Current swipe / total swipes", classes="help-item")
                yield Static("  HH:MM                Current time", classes="help-item")
                yield Static("", classes="help-section")

                # Tips
                yield Static("Tips", classes="section-title")
                yield Static("  • Use [key]Ctrl+R[/] to quickly regenerate responses you don't like", classes="help-item", markup=True)
                yield Static("  • Export your chats with [command]/export markdown[/]", classes="help-item", markup=True)
                yield Static("  • Monitor token usage in the status bar (red = approaching limit)", classes="help-item", markup=True)
                yield Static("  • Switch providers mid-chat with [command]/provider anthropic[/]", classes="help-item", markup=True)
                yield Static("  • Use swipes to explore different conversation paths", classes="help-item", markup=True)
                yield Static("", classes="help-section")

                # Footer
                yield Static("Press [key]Esc[/] or [key]Q[/] to close this help screen", classes="help-item", markup=True)

    def action_dismiss(self) -> None:
        """Dismiss the help screen."""
        self.app.pop_screen()
