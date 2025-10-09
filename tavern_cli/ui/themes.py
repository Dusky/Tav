"""
Theme system for Tav TUI.

This module provides a comprehensive theming system with multiple built-in
color schemes and support for custom themes. Themes control all visual aspects
of the interface including colors, backgrounds, borders, and text styling.

Classes:
    ThemeColors: Color definitions for a single theme
    Theme: Complete theme with colors and styling options
    ThemeManager: Manages theme loading, switching, and application

Functions:
    get_builtin_themes: Get dictionary of all built-in themes
    load_custom_theme: Load a theme from YAML file
"""

from typing import Optional
from dataclasses import dataclass
from pathlib import Path
import yaml


@dataclass
class ThemeColors:
    """
    Color palette for a theme.

    All colors are specified as Textual color strings, which can be:
    - Named colors: "red", "blue", "green", etc.
    - Hex colors: "#ff0000", "#00ff00", etc.
    - RGB: "rgb(255, 0, 0)"
    - HSL: "hsl(0, 100%, 50%)"

    Attributes:
        background: Main background color
        surface: Secondary background (panels, cards)
        primary: Primary accent color (highlights, active elements)
        secondary: Secondary accent color
        text: Primary text color
        text_muted: Dimmed/secondary text
        user_message_bg: Background for user messages
        user_message_text: Text color for user messages
        ai_message_bg: Background for AI messages
        ai_message_text: Text color for AI messages
        border: Border color
        border_active: Border color when focused/active
        status_bg: Status bar background
        status_text: Status bar text
        success: Success/positive color
        warning: Warning color
        error: Error/danger color
        info: Info/neutral color
        code_bg: Code block background
        code_text: Code block text
        link: Link/reference color
        action_text: Color for *action text* in messages
    """

    # Base colors
    background: str
    surface: str
    primary: str
    secondary: str

    # Text colors
    text: str
    text_muted: str

    # Message colors
    user_message_bg: str
    user_message_text: str
    ai_message_bg: str
    ai_message_text: str

    # UI elements
    border: str
    border_active: str
    status_bg: str
    status_text: str

    # Semantic colors
    success: str
    warning: str
    error: str
    info: str

    # Special colors
    code_bg: str
    code_text: str
    link: str
    action_text: str


@dataclass
class Theme:
    """
    Complete theme definition.

    A theme includes colors plus optional styling preferences like
    border style, message layout, and other visual options.

    Attributes:
        name: Theme display name
        description: Brief description of the theme
        colors: ThemeColors instance with color palette
        border_style: Border character style ("single", "double", "rounded", "heavy", "none")
        message_spacing: Vertical spacing between messages (0-2)
        compact_mode: Use compact message layout
        show_timestamps: Display message timestamps ("always", "hover", "never")
        show_sender_names: Display sender names in messages
    """

    name: str
    description: str
    colors: ThemeColors

    # Styling options
    border_style: str = "rounded"  # single, double, rounded, heavy, none
    message_spacing: int = 1  # 0, 1, or 2
    compact_mode: bool = False
    show_timestamps: str = "hover"  # always, hover, never
    show_sender_names: bool = True

    def to_dict(self) -> dict:
        """
        Convert theme to dictionary for serialization.

        Returns:
            Dictionary with theme data
        """
        return {
            "name": self.name,
            "description": self.description,
            "colors": {
                "background": self.colors.background,
                "surface": self.colors.surface,
                "primary": self.colors.primary,
                "secondary": self.colors.secondary,
                "text": self.colors.text,
                "text_muted": self.colors.text_muted,
                "user_message_bg": self.colors.user_message_bg,
                "user_message_text": self.colors.user_message_text,
                "ai_message_bg": self.colors.ai_message_bg,
                "ai_message_text": self.colors.ai_message_text,
                "border": self.colors.border,
                "border_active": self.colors.border_active,
                "status_bg": self.colors.status_bg,
                "status_text": self.colors.status_text,
                "success": self.colors.success,
                "warning": self.colors.warning,
                "error": self.colors.error,
                "info": self.colors.info,
                "code_bg": self.colors.code_bg,
                "code_text": self.colors.code_text,
                "link": self.colors.link,
                "action_text": self.colors.action_text,
            },
            "border_style": self.border_style,
            "message_spacing": self.message_spacing,
            "compact_mode": self.compact_mode,
            "show_timestamps": self.show_timestamps,
            "show_sender_names": self.show_sender_names,
        }


# Built-in theme definitions

def get_default_dark_theme() -> Theme:
    """
    Default dark theme with blue accents.

    Returns:
        Theme instance for default dark theme
    """
    colors = ThemeColors(
        background="#0e1419",
        surface="#1a1f26",
        primary="#58a6ff",
        secondary="#8b949e",
        text="#c9d1d9",
        text_muted="#6e7681",
        user_message_bg="#161b22",
        user_message_text="#c9d1d9",
        ai_message_bg="#0d1117",
        ai_message_text="#8b949e",
        border="#30363d",
        border_active="#58a6ff",
        status_bg="#161b22",
        status_text="#8b949e",
        success="#3fb950",
        warning="#d29922",
        error="#f85149",
        info="#58a6ff",
        code_bg="#161b22",
        code_text="#79c0ff",
        link="#58a6ff",
        action_text="#a371f7",
    )

    return Theme(
        name="Default Dark",
        description="Clean dark theme with blue accents",
        colors=colors,
    )


def get_gruvbox_theme() -> Theme:
    """
    Gruvbox dark theme - warm, retro color scheme.

    Returns:
        Theme instance for Gruvbox theme
    """
    colors = ThemeColors(
        background="#282828",
        surface="#3c3836",
        primary="#fe8019",
        secondary="#d65d0e",
        text="#ebdbb2",
        text_muted="#a89984",
        user_message_bg="#3c3836",
        user_message_text="#ebdbb2",
        ai_message_bg="#282828",
        ai_message_text="#d5c4a1",
        border="#504945",
        border_active="#fe8019",
        status_bg="#3c3836",
        status_text="#a89984",
        success="#b8bb26",
        warning="#fabd2f",
        error="#fb4934",
        info="#83a598",
        code_bg="#3c3836",
        code_text="#8ec07c",
        link="#83a598",
        action_text="#d3869b",
    )

    return Theme(
        name="Gruvbox",
        description="Warm, retro color scheme with earthy tones",
        colors=colors,
    )


def get_nord_theme() -> Theme:
    """
    Nord theme - cool, arctic color palette.

    Returns:
        Theme instance for Nord theme
    """
    colors = ThemeColors(
        background="#2e3440",
        surface="#3b4252",
        primary="#88c0d0",
        secondary="#81a1c1",
        text="#eceff4",
        text_muted="#d8dee9",
        user_message_bg="#3b4252",
        user_message_text="#eceff4",
        ai_message_bg="#2e3440",
        ai_message_text="#e5e9f0",
        border="#4c566a",
        border_active="#88c0d0",
        status_bg="#3b4252",
        status_text="#d8dee9",
        success="#a3be8c",
        warning="#ebcb8b",
        error="#bf616a",
        info="#81a1c1",
        code_bg="#3b4252",
        code_text="#8fbcbb",
        link="#5e81ac",
        action_text="#b48ead",
    )

    return Theme(
        name="Nord",
        description="Cool, arctic-inspired color palette",
        colors=colors,
    )


def get_catppuccin_mocha_theme() -> Theme:
    """
    Catppuccin Mocha theme - soothing pastel colors.

    Returns:
        Theme instance for Catppuccin Mocha theme
    """
    colors = ThemeColors(
        background="#1e1e2e",
        surface="#313244",
        primary="#89b4fa",
        secondary="#94e2d5",
        text="#cdd6f4",
        text_muted="#a6adc8",
        user_message_bg="#313244",
        user_message_text="#cdd6f4",
        ai_message_bg="#1e1e2e",
        ai_message_text="#bac2de",
        border="#45475a",
        border_active="#89b4fa",
        status_bg="#313244",
        status_text="#a6adc8",
        success="#a6e3a1",
        warning="#f9e2af",
        error="#f38ba8",
        info="#89b4fa",
        code_bg="#313244",
        code_text="#94e2d5",
        link="#89b4fa",
        action_text="#cba6f7",
    )

    return Theme(
        name="Catppuccin Mocha",
        description="Soothing pastel colors on dark background",
        colors=colors,
    )


def get_solarized_dark_theme() -> Theme:
    """
    Solarized Dark theme - precision colors for optimal readability.

    Returns:
        Theme instance for Solarized Dark theme
    """
    colors = ThemeColors(
        background="#002b36",
        surface="#073642",
        primary="#268bd2",
        secondary="#2aa198",
        text="#839496",
        text_muted="#586e75",
        user_message_bg="#073642",
        user_message_text="#93a1a1",
        ai_message_bg="#002b36",
        ai_message_text="#839496",
        border="#586e75",
        border_active="#268bd2",
        status_bg="#073642",
        status_text="#586e75",
        success="#859900",
        warning="#b58900",
        error="#dc322f",
        info="#268bd2",
        code_bg="#073642",
        code_text="#2aa198",
        link="#268bd2",
        action_text="#6c71c4",
    )

    return Theme(
        name="Solarized Dark",
        description="Precision colors for optimal readability",
        colors=colors,
    )


def get_monokai_theme() -> Theme:
    """
    Monokai theme - vibrant colors on dark background.

    Returns:
        Theme instance for Monokai theme
    """
    colors = ThemeColors(
        background="#272822",
        surface="#3e3d32",
        primary="#66d9ef",
        secondary="#a6e22e",
        text="#f8f8f2",
        text_muted="#75715e",
        user_message_bg="#3e3d32",
        user_message_text="#f8f8f2",
        ai_message_bg="#272822",
        ai_message_text="#f8f8f0",
        border="#49483e",
        border_active="#66d9ef",
        status_bg="#3e3d32",
        status_text="#75715e",
        success="#a6e22e",
        warning="#e6db74",
        error="#f92672",
        info="#66d9ef",
        code_bg="#3e3d32",
        code_text="#a6e22e",
        link="#66d9ef",
        action_text="#ae81ff",
    )

    return Theme(
        name="Monokai",
        description="Vibrant colors inspired by the classic Monokai theme",
        colors=colors,
    )


def get_cyberpunk_theme() -> Theme:
    """
    Cyberpunk theme - neon colors on dark background.

    Returns:
        Theme instance for Cyberpunk theme
    """
    colors = ThemeColors(
        background="#0a0e27",
        surface="#1a1f3a",
        primary="#00ffff",
        secondary="#ff00ff",
        text="#00ff00",
        text_muted="#00aa88",
        user_message_bg="#1a1f3a",
        user_message_text="#00ff00",
        ai_message_bg="#0a0e27",
        ai_message_text="#00ffff",
        border="#ff00ff",
        border_active="#00ffff",
        status_bg="#1a1f3a",
        status_text="#00aa88",
        success="#00ff00",
        warning="#ffff00",
        error="#ff0066",
        info="#00ffff",
        code_bg="#1a1f3a",
        code_text="#00ff00",
        link="#00ffff",
        action_text="#ff00ff",
    )

    return Theme(
        name="Cyberpunk",
        description="Neon colors and futuristic vibes",
        colors=colors,
    )


def get_dracula_theme() -> Theme:
    """
    Dracula theme - elegant dark theme with purple accents.

    Returns:
        Theme instance for Dracula theme
    """
    colors = ThemeColors(
        background="#282a36",
        surface="#44475a",
        primary="#bd93f9",
        secondary="#8be9fd",
        text="#f8f8f2",
        text_muted="#6272a4",
        user_message_bg="#44475a",
        user_message_text="#f8f8f2",
        ai_message_bg="#282a36",
        ai_message_text="#f8f8f2",
        border="#6272a4",
        border_active="#bd93f9",
        status_bg="#44475a",
        status_text="#6272a4",
        success="#50fa7b",
        warning="#f1fa8c",
        error="#ff5555",
        info="#8be9fd",
        code_bg="#44475a",
        code_text="#50fa7b",
        link="#8be9fd",
        action_text="#ff79c6",
    )

    return Theme(
        name="Dracula",
        description="Elegant dark theme with purple accents",
        colors=colors,
    )


def get_tokyo_night_theme() -> Theme:
    """
    Tokyo Night theme - deep blue night theme.

    Returns:
        Theme instance for Tokyo Night theme
    """
    colors = ThemeColors(
        background="#1a1b26",
        surface="#24283b",
        primary="#7aa2f7",
        secondary="#7dcfff",
        text="#c0caf5",
        text_muted="#565f89",
        user_message_bg="#24283b",
        user_message_text="#c0caf5",
        ai_message_bg="#1a1b26",
        ai_message_text="#a9b1d6",
        border="#565f89",
        border_active="#7aa2f7",
        status_bg="#24283b",
        status_text="#565f89",
        success="#9ece6a",
        warning="#e0af68",
        error="#f7768e",
        info="#7dcfff",
        code_bg="#24283b",
        code_text="#7dcfff",
        link="#7aa2f7",
        action_text="#bb9af7",
    )

    return Theme(
        name="Tokyo Night",
        description="Deep blue night theme inspired by Tokyo",
        colors=colors,
    )


def get_one_dark_theme() -> Theme:
    """
    One Dark theme - popular Atom editor dark theme.

    Returns:
        Theme instance for One Dark theme
    """
    colors = ThemeColors(
        background="#282c34",
        surface="#3e4451",
        primary="#61afef",
        secondary="#56b6c2",
        text="#abb2bf",
        text_muted="#5c6370",
        user_message_bg="#3e4451",
        user_message_text="#abb2bf",
        ai_message_bg="#282c34",
        ai_message_text="#abb2bf",
        border="#5c6370",
        border_active="#61afef",
        status_bg="#3e4451",
        status_text="#5c6370",
        success="#98c379",
        warning="#e5c07b",
        error="#e06c75",
        info="#61afef",
        code_bg="#3e4451",
        code_text="#56b6c2",
        link="#61afef",
        action_text="#c678dd",
    )

    return Theme(
        name="One Dark",
        description="Popular Atom editor dark theme",
        colors=colors,
    )


def get_material_theme() -> Theme:
    """
    Material theme - Google Material Design dark theme.

    Returns:
        Theme instance for Material theme
    """
    colors = ThemeColors(
        background="#263238",
        surface="#37474f",
        primary="#80cbc4",
        secondary="#82aaff",
        text="#eeffff",
        text_muted="#546e7a",
        user_message_bg="#37474f",
        user_message_text="#eeffff",
        ai_message_bg="#263238",
        ai_message_text="#eeffff",
        border="#546e7a",
        border_active="#80cbc4",
        status_bg="#37474f",
        status_text="#546e7a",
        success="#c3e88d",
        warning="#ffcb6b",
        error="#f07178",
        info="#82aaff",
        code_bg="#37474f",
        code_text="#89ddff",
        link="#82aaff",
        action_text="#c792ea",
    )

    return Theme(
        name="Material",
        description="Google Material Design dark theme",
        colors=colors,
    )


def get_solarized_light_theme() -> Theme:
    """
    Solarized Light theme - precision light theme for readability.

    Returns:
        Theme instance for Solarized Light theme
    """
    colors = ThemeColors(
        background="#fdf6e3",
        surface="#eee8d5",
        primary="#268bd2",
        secondary="#2aa198",
        text="#657b83",
        text_muted="#93a1a1",
        user_message_bg="#eee8d5",
        user_message_text="#586e75",
        ai_message_bg="#fdf6e3",
        ai_message_text="#657b83",
        border="#93a1a1",
        border_active="#268bd2",
        status_bg="#eee8d5",
        status_text="#93a1a1",
        success="#859900",
        warning="#b58900",
        error="#dc322f",
        info="#268bd2",
        code_bg="#eee8d5",
        code_text="#2aa198",
        link="#268bd2",
        action_text="#6c71c4",
    )

    return Theme(
        name="Solarized Light",
        description="Precision light theme for optimal readability",
        colors=colors,
    )


def get_builtin_themes() -> dict[str, Theme]:
    """
    Get all built-in themes.

    Returns:
        Dictionary mapping theme names (lowercase) to Theme instances
    """
    themes = [
        get_default_dark_theme(),
        get_gruvbox_theme(),
        get_nord_theme(),
        get_catppuccin_mocha_theme(),
        get_solarized_dark_theme(),
        get_solarized_light_theme(),
        get_monokai_theme(),
        get_cyberpunk_theme(),
        get_dracula_theme(),
        get_tokyo_night_theme(),
        get_one_dark_theme(),
        get_material_theme(),
    ]

    return {theme.name.lower().replace(" ", "_"): theme for theme in themes}


def load_custom_theme(theme_path: Path) -> Optional[Theme]:
    """
    Load a custom theme from a YAML file.

    The YAML file should have this structure:
    ```yaml
    name: "My Theme"
    description: "A custom theme"
    colors:
      background: "#000000"
      surface: "#111111"
      # ... all other colors
    border_style: "rounded"
    message_spacing: 1
    compact_mode: false
    show_timestamps: "hover"
    show_sender_names: true
    ```

    Args:
        theme_path: Path to the YAML theme file

    Returns:
        Theme instance if successful, None if loading failed

    Example:
        >>> theme = load_custom_theme(Path("~/.tav/themes/my_theme.yaml"))
        >>> if theme:
        ...     print(f"Loaded: {theme.name}")
    """
    if not theme_path.exists():
        return None

    try:
        with open(theme_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        # Extract colors
        color_data = data.get('colors', {})
        colors = ThemeColors(
            background=color_data.get('background', '#000000'),
            surface=color_data.get('surface', '#111111'),
            primary=color_data.get('primary', '#0000ff'),
            secondary=color_data.get('secondary', '#00ffff'),
            text=color_data.get('text', '#ffffff'),
            text_muted=color_data.get('text_muted', '#888888'),
            user_message_bg=color_data.get('user_message_bg', '#111111'),
            user_message_text=color_data.get('user_message_text', '#ffffff'),
            ai_message_bg=color_data.get('ai_message_bg', '#000000'),
            ai_message_text=color_data.get('ai_message_text', '#cccccc'),
            border=color_data.get('border', '#444444'),
            border_active=color_data.get('border_active', '#0000ff'),
            status_bg=color_data.get('status_bg', '#111111'),
            status_text=color_data.get('status_text', '#888888'),
            success=color_data.get('success', '#00ff00'),
            warning=color_data.get('warning', '#ffff00'),
            error=color_data.get('error', '#ff0000'),
            info=color_data.get('info', '#00ffff'),
            code_bg=color_data.get('code_bg', '#111111'),
            code_text=color_data.get('code_text', '#00ff00'),
            link=color_data.get('link', '#0000ff'),
            action_text=color_data.get('action_text', '#ff00ff'),
        )

        # Create theme
        theme = Theme(
            name=data.get('name', 'Custom Theme'),
            description=data.get('description', 'A custom theme'),
            colors=colors,
            border_style=data.get('border_style', 'rounded'),
            message_spacing=data.get('message_spacing', 1),
            compact_mode=data.get('compact_mode', False),
            show_timestamps=data.get('show_timestamps', 'hover'),
            show_sender_names=data.get('show_sender_names', True),
        )

        return theme

    except Exception as e:
        # Failed to load theme
        return None


class ThemeManager:
    """
    Manages themes for the application.

    Handles loading built-in and custom themes, switching between themes,
    and providing theme data to the UI.

    Attributes:
        current_theme: Currently active theme
        themes: Dictionary of all available themes

    Example:
        >>> manager = ThemeManager()
        >>> manager.set_theme("gruvbox")
        >>> print(manager.current_theme.name)
        'Gruvbox'
    """

    def __init__(self, initial_theme: str = "default_dark"):
        """
        Initialize the theme manager.

        Args:
            initial_theme: Name of the initial theme to load
        """
        self.themes = get_builtin_themes()
        self.current_theme = self.themes.get(
            initial_theme.lower().replace(" ", "_"),
            get_default_dark_theme()
        )

    def set_theme(self, theme_name: str) -> bool:
        """
        Switch to a different theme.

        Args:
            theme_name: Name of the theme to switch to (case-insensitive)

        Returns:
            True if theme was switched, False if theme not found

        Example:
            >>> manager.set_theme("nord")
            True
        """
        theme_key = theme_name.lower().replace(" ", "_")

        if theme_key in self.themes:
            self.current_theme = self.themes[theme_key]
            return True

        return False

    def add_custom_theme(self, theme: Theme) -> None:
        """
        Add a custom theme to the available themes.

        Args:
            theme: Theme instance to add

        Example:
            >>> custom = load_custom_theme(Path("my_theme.yaml"))
            >>> if custom:
            ...     manager.add_custom_theme(custom)
        """
        theme_key = theme.name.lower().replace(" ", "_")
        self.themes[theme_key] = theme

    def load_custom_theme_file(self, theme_path: Path) -> bool:
        """
        Load and add a custom theme from a file.

        Args:
            theme_path: Path to the theme YAML file

        Returns:
            True if loaded successfully, False otherwise

        Example:
            >>> manager.load_custom_theme_file(Path("~/.tav/my_theme.yaml"))
            True
        """
        theme = load_custom_theme(theme_path)

        if theme:
            self.add_custom_theme(theme)
            return True

        return False

    def get_theme_names(self) -> list[str]:
        """
        Get list of all available theme names.

        Returns:
            List of theme names

        Example:
            >>> names = manager.get_theme_names()
            >>> print(names)
            ['Default Dark', 'Gruvbox', 'Nord', ...]
        """
        return [theme.name for theme in self.themes.values()]

    def get_theme(self, theme_name: str) -> Optional[Theme]:
        """
        Get a theme by name.

        Args:
            theme_name: Name of the theme (case-insensitive)

        Returns:
            Theme instance if found, None otherwise

        Example:
            >>> theme = manager.get_theme("monokai")
            >>> if theme:
            ...     print(theme.description)
        """
        theme_key = theme_name.lower().replace(" ", "_")
        return self.themes.get(theme_key)
