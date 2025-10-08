# Project Specification: Terminal Roleplay Chat App

## Overview
Build a terminal-based AI roleplay/chat application inspired by SillyTavern, focusing on clean architecture, readability, and core functionality. The app should feel fast, keyboard-driven, and distraction-free.

## Project Name
`tav`

## Code Quality Requirements

### CRITICAL: Make code beginner-friendly
- Use comprehensive type hints on ALL functions and classes
- Add docstrings to every module, class, and function (Google style)
- Include inline comments explaining non-obvious logic
- Keep functions small (max 30 lines when possible)
- Use descriptive variable names (no single letters except loop counters)
- Organize related code into clearly named modules

### Example of expected code quality:
```python
from pathlib import Path
from typing import Optional

class CharacterCard:
    """
    Represents a character card with all metadata.
    
    Character cards are stored as PNG files with embedded JSON data
    following the Character Card V2 specification.
    
    Attributes:
        name: The character's display name
        description: Physical appearance and background
        personality: Brief personality summary
        first_message: The initial greeting
    """
    
    def __init__(self, name: str, description: str, personality: str, first_message: str):
        """
        Initialize a new character card.
        
        Args:
            name: Character's name (required)
            description: Character description (required)
            personality: Personality traits (required)
            first_message: Opening message (required)
        """
        self.name = name
        self.description = description
        self.personality = personality
        self.first_message = first_message
    
    def to_dict(self) -> dict:
        """
        Convert character to dictionary for JSON serialization.
        
        Returns:
            Dictionary with all character data following V2 spec
        """
        # Build V2 format with spec identifier
        return {
            "spec": "chara_card_v2",
            "spec_version": "2.0",
            "data": {
                "name": self.name,
                "description": self.description,
                # ... etc
            }
        }
```

## Project Structure

```
tav/
├── pyproject.toml              # Project metadata and dependencies
├── README.md                   # User documentation
├── .gitignore                  # Git ignore file
├── tavern_cli/                 # Main package
│   ├── __init__.py
│   ├── main.py                 # CLI entry point
│   │
│   ├── models/                 # Data models (Pydantic)
│   │   ├── __init__.py
│   │   ├── character.py        # CharacterCard class
│   │   ├── message.py          # Message and Swipe classes
│   │   ├── chat.py             # ChatMetadata class
│   │   ├── lorebook.py         # WorldInfoEntry class
│   │   └── settings.py         # AppSettings class
│   │
│   ├── storage/                # File operations
│   │   ├── __init__.py
│   │   ├── characters.py       # Load/save character PNGs
│   │   ├── chats.py            # JSONL chat persistence
│   │   ├── lorebooks.py        # World info management
│   │   └── config.py           # Settings and API keys
│   │
│   ├── api/                    # LLM API integrations
│   │   ├── __init__.py
│   │   ├── base.py             # Abstract provider interface
│   │   ├── openai.py           # OpenAI implementation
│   │   ├── anthropic.py        # Claude implementation
│   │   └── streaming.py        # SSE stream parsing
│   │
│   ├── prompt/                 # Prompt construction
│   │   ├── __init__.py
│   │   ├── builder.py          # Main prompt assembly
│   │   ├── context.py          # Context window management
│   │   ├── lorebook.py         # World info injection
│   │   └── macros.py           # {{char}}/{{user}} replacement
│   │
│   ├── ui/                     # Terminal UI (Textual)
│   │   ├── __init__.py
│   │   ├── app.py              # Main Textual app
│   │   ├── chat_screen.py      # Chat view
│   │   ├── character_select.py # Character selection menu
│   │   ├── settings_screen.py  # Settings UI
│   │   └── widgets/            # Custom widgets
│   │       ├── __init__.py
│   │       ├── chat_display.py # Scrollable chat messages
│   │       ├── status_bar.py   # Token count, model info
│   │       └── message_input.py # Multi-line input
│   │
│   └── utils/                  # Utilities
│       ├── __init__.py
│       ├── tokenizers.py       # Token counting (tiktoken)
│       └── commands.py         # Slash command parser
│
└── tests/                      # Test suite
    ├── __init__.py
    ├── test_characters.py
    ├── test_chats.py
    └── test_prompts.py
```

## Technology Stack

Use these specific versions:

```toml
[project]
name = "tav"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    "textual>=0.47.0",       # TUI framework
    "pydantic>=2.5.0",       # Data validation
    "httpx>=0.26.0",         # Async HTTP
    "tiktoken>=0.5.2",       # Tokenizer
    "pillow>=10.1.0",        # Image processing
    "aiofiles>=23.2.1",      # Async file I/O
    "pyyaml>=6.0.1",         # Config files
    "click>=8.1.7",          # CLI args
]
```

## Implementation Phases

### Phase 1: Core Foundation (Build this FIRST)

**Goal**: Get a minimal chat working end-to-end

**Files to create**:

1. **`models/character.py`**
   - `CharacterCard` Pydantic model with V2 spec support
   - Must handle both V1 (legacy) and V2 formats
   - Include all fields from the spec: name, description, personality, scenario, first_mes, mes_example
   - V2 additions: system_prompt, alternate_greetings, tags, creator, character_book

2. **`models/message.py`**
   - `Message` class with fields: name, is_user, mes (text), send_date, swipe_id, swipes list, extra dict
   - `ChatHistory` class to manage list of messages

3. **`storage/characters.py`**
   - `load_character(png_path: Path) -> CharacterCard` - Extract JSON from PNG EXIF
   - `save_character(character: CharacterCard, avatar: Image, output_path: Path)` - Embed JSON in PNG
   - `list_characters(data_dir: Path) -> list[str]` - List all character files

4. **`storage/chats.py`**
   - `save_message(character_name: str, chat_id: str, message: Message)` - Append to JSONL
   - `load_chat(character_name: str, chat_id: str) -> list[Message]` - Read JSONL
   - Support the header format (first line contains metadata)

5. **`storage/config.py`**
   - `AppSettings` Pydantic model with: api_key, model_name, temperature, max_tokens, data_directory
   - `load_settings() -> AppSettings` - Load from YAML or create defaults
   - `save_settings(settings: AppSettings)` - Persist to YAML

6. **`api/openai.py`**
   - `OpenAIProvider` class with:
     - `async stream_chat(messages: list[dict]) -> AsyncIterator[str]` - Streaming chat
     - Proper error handling for API failures
     - Use httpx with streaming

7. **`prompt/builder.py`**
   - `PromptBuilder` class with:
     - `build_messages(character: CharacterCard, chat_history: list[Message]) -> list[dict]`
     - Construct OpenAI-format messages from character card + history
     - Apply macro replacement ({{char}}, {{user}})

8. **`ui/app.py`**
   - Minimal Textual app with:
     - Chat display (scrolling message list)
     - Input field at bottom
     - Send message → call API → display response
     - Stream response token-by-token

9. **`main.py`**
   - Entry point with Click:
     - `tav chat <character-name>` - Start chat
     - `tav list` - List characters
     - `tav import <png-file>` - Import character

**Success criteria**: Can load a character, chat with OpenAI, see streaming responses, and have conversation saved to JSONL.

### Phase 2: Swipes and Alternatives

**Files to add/modify**:

1. **`ui/widgets/chat_display.py`**
   - Display current swipe with indicator: `[Swipe 2/4]`
   - Show keyboard hints: `← → to cycle swipes | Space for new`
   - Handle arrow key events to cycle swipes

2. **`models/message.py`** (enhance)
   - Add `add_swipe(text: str)` method
   - Add `set_active_swipe(index: int)` method
   - Update `mes` property to return current swipe

3. **`ui/app.py`** (enhance)
   - Keybindings: Left/Right arrows to cycle swipes
   - Space bar to generate new swipe
   - Show swipe count in status bar

**Success criteria**: Can generate multiple alternative responses and cycle through them with arrow keys.

### Phase 3: Lorebook/World Info

**Files to add**:

1. **`models/lorebook.py`**
   - `WorldInfoEntry` with: keys, content, enabled, priority, constant, case_sensitive
   - `WorldInfoBook` to manage collection of entries

2. **`storage/lorebooks.py`**
   - `load_lorebook(path: Path) -> WorldInfoBook` - Load JSON format
   - `save_lorebook(book: WorldInfoBook, path: Path)` - Save JSON

3. **`prompt/lorebook.py`**
   - `match_entries(scan_text: str, entries: list[WorldInfoEntry]) -> list[WorldInfoEntry]`
   - Support regex in keys: `/pattern/flags` format
   - Sort by priority
   - Apply token budget limits

4. **`prompt/builder.py`** (enhance)
   - Integrate lorebook injection
   - Build scan buffer from recent messages
   - Insert activated entries into prompt

**Success criteria**: Loading a lorebook JSON, keywords trigger entries, entries inject into context with proper priority.

### Phase 4: Multiple Providers

**Files to add**:

1. **`api/base.py`**
   - `APIProvider` abstract base class with `stream_chat` method

2. **`api/anthropic.py`**
   - `AnthropicProvider` implementing the base class
   - Handle Claude's specific message format
   - Stream responses properly

3. **`utils/commands.py`**
   - Slash command parser: `/model gpt-4`, `/model claude-sonnet`
   - Command registry and handler system

**Success criteria**: Can switch between OpenAI and Claude mid-conversation with `/model` command.

### Phase 5: Polish and UX

**Files to add/enhance**:

1. **`ui/widgets/status_bar.py`**
   - Show: model name, context tokens (used/max), active WI count, swipe indicator

2. **`utils/tokenizers.py`**
   - `count_tokens(text: str, model: str) -> int` using tiktoken
   - Cache tokenizer instances

3. **`ui/character_select.py`**
   - Fuzzy search character list
   - Show character preview (name, first message preview)
   - Arrow keys to navigate, Enter to select

4. **`utils/commands.py`** (enhance)
   - `/regen` - Regenerate last response
   - `/edit` - Edit last user message
   - `/export` - Export chat to markdown
   - `/lore` - Show active lorebook entries
   - `/stats` - Token usage statistics

**Success criteria**: Polished UX with helpful commands, clear status information, and smooth navigation.

## Critical Data Format Specifications

### Character Card V2 Format

When loading/saving characters, follow this EXACT structure:

```json
{
  "spec": "chara_card_v2",
  "spec_version": "2.0",
  "data": {
    "name": "Character Name",
    "description": "Physical description...",
    "personality": "Personality traits...",
    "scenario": "Context of interaction...",
    "first_mes": "Initial greeting",
    "mes_example": "Example dialogue",
    "creator_notes": "Notes (not in prompt)",
    "system_prompt": "Override system prompt",
    "post_history_instructions": "After chat history",
    "alternate_greetings": ["Alt greeting 1", "Alt greeting 2"],
    "tags": ["tag1", "tag2"],
    "creator": "Creator name",
    "character_version": "1.0",
    "extensions": {},
    "character_book": {
      "entries": [
        {
          "keys": ["keyword1", "keyword2"],
          "content": "Lorebook entry content",
          "enabled": true,
          "insertion_order": 100,
          "case_sensitive": false,
          "constant": false,
          "priority": 10,
          "extensions": {}
        }
      ]
    }
  }
}
```

### JSONL Chat Format

Each chat file contains:
- Line 1: Header with metadata
- Lines 2+: Individual messages

```jsonl
{"user_name":"User","character_name":"Alice","create_date":"2024-01-15@10h30m15s","chat_metadata":{"note_prompt":"","note_interval":1}}
{"name":"Alice","is_user":false,"mes":"Hello! How are you?","send_date":"2024-01-15@10h30m16s","swipe_id":0,"swipes":["Hello! How are you?","Hi there!"],"extra":{"api":"openai","model":"gpt-4"}}
{"name":"User","is_user":true,"mes":"I'm doing great!","send_date":"2024-01-15@10h30m45s","swipes":[],"extra":{}}
```

### Macro Replacement Rules

Replace these in ALL text that goes to the AI:
- `{{char}}` → Character name
- `{{user}}` → User name  
- `{{User}}` → User name (capitalized variant)
- `<BOT>` → Character name (legacy)
- `<USER>` → User name (legacy)

## UI/UX Requirements

### Keyboard Shortcuts

Must implement:
- `Ctrl+C` - Exit
- `↑/↓` - Scroll chat history
- `←/→` - Cycle swipes
- `Space` - Generate new swipe (when on last message)
- `Tab` - Autocomplete slash commands
- `Ctrl+R` - Regenerate last response
- `Ctrl+E` - Edit last user message

### Status Bar Format

Always show at top:
```
┌─────────────────────────────────────────────────────────────────┐
│ Alice (GPT-4) | Ctx: 2.3k/8k | WI: 3 | Swipe: 2/4 | 18:45      │
└─────────────────────────────────────────────────────────────────┘
```

### Streaming Display

When AI is responding:
- Show partial text as it arrives
- Display "▊" cursor at end
- Show `[streaming...]` in status
- Allow Ctrl+C to cancel mid-stream

## Error Handling

Every async function should handle common errors:

```python
async def stream_chat(self, messages: list[dict]) -> AsyncIterator[str]:
    """Stream chat completion from API."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # ... API call
            yield chunk
    except httpx.TimeoutException:
        logger.error("API request timed out")
        raise ChatError("Request timed out after 30 seconds")
    except httpx.HTTPError as e:
        logger.error(f"HTTP error: {e}")
        raise ChatError(f"API error: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise ChatError(f"Unexpected error: {e}")
```

## Testing Requirements

Write tests for:
- Character loading/saving from PNG
- JSONL chat persistence
- Macro replacement
- Lorebook keyword matching
- Token counting
- Message swipe management

Use pytest with async support:
```python
import pytest

@pytest.mark.asyncio
async def test_load_character():
    """Test loading character from PNG file."""
    char = await load_character(Path("test_character.png"))
    assert char.name == "Alice"
    assert char.spec == "chara_card_v2"
```

## Configuration and Defaults

Default `settings.yaml`:
```yaml
# API Configuration
api:
  provider: openai  # openai | anthropic
  openai_key: ""
  anthropic_key: ""
  model: gpt-4-turbo-preview
  
# Generation Settings
generation:
  temperature: 0.9
  max_tokens: 500
  top_p: 1.0
  
# App Settings
app:
  data_directory: ~/.tav
  user_name: User
  theme: dark
  
# Context Settings
context:
  max_context: 8192
  lorebook_budget: 2048
  scan_depth: 10
```

## Documentation Requirements

Every module needs a header comment:
```python
"""
Character storage management.

This module handles loading and saving character cards from PNG files
with embedded JSON data. Supports both Character Card V1 and V2 formats.

Functions:
    load_character: Load character from PNG file
    save_character: Save character to PNG file
    list_characters: Get all available characters
"""
```

## Development Workflow

**Build in this order**:
1. Phase 1 first - get basic chat working
2. Test thoroughly before moving to Phase 2
3. Commit after each working feature
4. Keep main branch always working

**Don't**:
- Don't build everything at once
- Don't skip type hints
- Don't skip docstrings
- Don't use abbreviations in variable names
- Don't commit broken code

## Final Checklist

Before considering Phase 1 complete:
- [ ] Can import a SillyTavern character PNG
- [ ] Can start a chat and see character's first message
- [ ] Can send messages and get streaming responses
- [ ] Messages save to JSONL file
- [ ] Can exit and resume chat (loads from JSONL)
- [ ] Settings save to YAML file
- [ ] Has helpful error messages for missing API key
- [ ] Code has type hints on all functions
- [ ] Code has docstrings on all classes/functions
- [ ] README explains how to install and use

Before considering all phases complete:
- [ ] All Phase 1 items work
- [ ] Can cycle through swipes with arrow keys
- [ ] Lorebook entries activate on keywords
- [ ] Can switch between OpenAI and Claude
- [ ] Has slash command system
- [ ] Has status bar with token counts
- [ ] Can export chat to markdown
- [ ] Has tests for core functionality
- [ ] Has user documentation

## Getting Started

When you begin implementation:

1. **Create project structure** with all directories
2. **Set up pyproject.toml** with dependencies
3. **Create empty __init__.py** files
4. **Build Phase 1 in order**: models → storage → api → prompt → ui → main
5. **Test each component** before moving to next
6. **Commit frequently** with clear messages

Remember: The goal is **working, readable code** that's easy to maintain and extend. Quality over speed.
