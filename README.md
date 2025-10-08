# Tav

Terminal-based AI roleplay and chat application supporting SillyTavern V2 character cards. Tav provides a keyboard-driven, distraction-free interface for conversing with AI characters using OpenAI, Anthropic, Google, DeepSeek, or compatible local models.

## What This Is

Tav is a terminal user interface (TUI) for AI roleplay that runs entirely in your terminal. If you use SillyTavern for character-based AI chat but want a faster, keyboard-driven experience without the browser overhead, Tav provides that alternative. The application handles character cards in the same format as SillyTavern (PNG files with embedded JSON), manages conversation history with support for alternative responses (swipes), and integrates dynamic world information (lorebooks) into conversations.

Unlike web-based interfaces, Tav focuses on speed and keyboard efficiency. All navigation uses keyboard shortcuts, conversations stream in real-time with token-by-token display, and the interface updates reactively without page reloads. The application is designed for users comfortable working in the terminal who want the character roleplay features of SillyTavern without leaving their command-line environment.

Tav is not a replacement for SillyTavern's extensive feature set, but rather a focused alternative for users who prioritize terminal workflows and keyboard navigation over graphical interfaces.

## Installation

Tav requires Python 3.11 or newer. The application uses several dependencies for TUI rendering (Textual), API communication (httpx), and image processing (Pillow).

Install from the repository:

```bash
git clone https://github.com/yourusername/tav.git
cd tav
pip install -e .
```

This installs Tav in editable mode, making the `tav` command available in your terminal.

### Setting Up API Keys

Tav accesses AI providers through API keys. You can configure keys either through environment variables or in the settings file.

Using environment variables (recommended for security):

```bash
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
export GOOGLE_API_KEY="..."
export DEEPSEEK_API_KEY="..."
```

Alternatively, store keys in `~/.tav/settings.yaml`. The application creates this file automatically on first run with default values. Edit it to add your API keys:

```yaml
api:
  provider: openai
  openai_key: "sk-..."
  anthropic_key: ""
  google_key: ""
  model: gpt-4-turbo-preview
```

Environment variables take precedence over settings file values, allowing you to keep sensitive keys out of the configuration file.

## Basic Usage

Start a chat with a character by name:

```bash
tav chat alice
```

If this is your first time chatting with Alice, Tav creates a new conversation. On subsequent runs, it resumes the most recent chat. To explicitly start a new conversation, use the `--new` flag:

```bash
tav chat alice --new
```

Tav looks for character files in `~/.tav/characters/`. Character cards are PNG files with embedded JSON data following the SillyTavern V2 specification. You can also provide a direct path to a character file:

```bash
tav chat ./my_character.png
```

### Interface Navigation

The chat interface consists of three sections: a status bar at the top, the conversation history in the middle, and an input field at the bottom. The status bar displays your current provider and model, token usage with color-coded warnings, active lorebook entries, swipe information, and the current time.

Type your message in the input field and press Enter to send. The AI response streams in real-time, appearing token by token. You can generate alternative responses (swipes) by pressing Ctrl+R to regenerate the last message or Ctrl+N to create a new swipe. Navigate between existing swipes using the Left and Right arrow keys. The status bar shows your position (for example, "Swipe 2/4" means you're viewing the second of four alternative responses).

Press F1 at any time to view all keyboard shortcuts and slash commands. Press Ctrl+C to exit and save the conversation.

### Common Workflows

To import a character card downloaded from the internet:

```bash
tav import character.png
```

This validates the character data and copies the file to your characters directory. List all available characters:

```bash
tav list
```

Switch to a different AI provider mid-conversation using slash commands. Type `/provider anthropic` to switch to Claude, or `/model gpt-4` to change models. The `/help` command shows all available commands.

Export a conversation to markdown for sharing or archiving:

```bash
/export markdown
```

This creates a timestamped file in your current directory with formatted conversation history, character information, and metadata.

## Features

### Character Card Support
- Import and load SillyTavern V2 character cards (automatic V1 to V2 conversion)
- PNG files with embedded JSON character data
- Support for alternate greetings, tags, creator attribution, and character versions
- Embedded character books (lorebooks) in character cards

### Conversation Management
- Persistent conversation history in JSONL format
- Automatic saving after each message
- Resume previous conversations or start new ones
- Multiple conversations per character with automatic timestamping
- Full conversation export to markdown, plain text, or JSON

### Alternative Responses (Swipes)
- Generate multiple AI responses for any message
- Navigate between alternatives without losing previous versions
- Create new alternatives at any point in the conversation
- All alternatives saved with generation metadata
- Visual indicator showing current swipe and total count

### Dynamic World Information
- Lorebook entries activated by keyword triggers
- Support for regex patterns in keywords
- Priority and insertion order control
- Token budget management for context limits
- Constant entries that always inject
- Selective entries requiring multiple keyword matches
- Case-sensitive and case-insensitive matching
- Real-time display of active entries

### Multiple AI Providers
- OpenAI (GPT-4, GPT-4 Turbo, GPT-3.5 Turbo, O1 models)
- Anthropic (Claude 3 Opus, Claude 3 Sonnet, Claude 3 Haiku)
- Google (Gemini 1.5 Pro, Gemini Pro)
- DeepSeek (DeepSeek Chat, DeepSeek Coder)
- OpenAI-compatible endpoints (local models via vLLM, Ollama, etc.)
- Switch providers mid-conversation without restarting
- Per-provider token counting and context limits

### User Interface
- Real-time streaming responses with token-by-token display
- Color-coded token usage warnings (green under 50%, yellow 50-80%, red over 80%)
- Status bar with provider, model, tokens, lorebook count, swipe info, and time
- Interactive settings editor (Ctrl+S to save)
- Searchable character selection screen with preview
- F1 help overlay with all commands and shortcuts

### Slash Commands
- `/provider <name>` - Switch AI provider
- `/model <name>` - Change model
- `/endpoint <url>` - Set custom endpoint for compatible mode
- `/regen` - Regenerate last response as new swipe
- `/retry` - Retry last response (same swipe)
- `/clear` - Start fresh conversation (saves current first)
- `/export [format]` - Export to markdown, txt, or json
- `/stats` - View token usage statistics
- `/lore` - Show active lorebook entries
- `/providers` - List available providers
- `/models` - List models for current provider
- `/help` - Show all commands

## Configuration

Tav stores all configuration in `~/.tav/settings.yaml`. The application generates this file with default values on first run. The file uses YAML format with sections for API settings, generation parameters, context management, and lorebook behavior.

### API Configuration

```yaml
api:
  provider: openai
  openai_key: ""
  anthropic_key: ""
  google_key: ""
  deepseek_key: ""
  compatible_endpoint: ""
  compatible_key: ""
  model: gpt-4-turbo-preview
```

The `provider` field determines which AI service to use. Valid values are `openai`, `anthropic`, `google`, `deepseek`, or `compatible`. API keys can be specified here or through environment variables. For compatible mode, set `compatible_endpoint` to your local model server URL (for example, `http://localhost:8000/v1`). Most local servers do not require an API key, so `compatible_key` can remain empty.

### Generation Parameters

```yaml
generation:
  temperature: 0.9
  max_tokens: 500
  top_p: 1.0
  frequency_penalty: 0.0
  presence_penalty: 0.0
```

Temperature controls randomness in responses (0.0 to 2.0, where higher values produce more creative and varied outputs). The max_tokens setting limits response length. Top_p implements nucleus sampling (0.0 to 1.0). Frequency and presence penalties affect token repetition (-2.0 to 2.0).

### Context Settings

```yaml
context:
  max_context: 8192
  lorebook_budget: 2048
  scan_depth: 10
  use_example_messages: true
```

The max_context value sets the maximum token count for the entire prompt (including character description, conversation history, and lorebook entries). The lorebook_budget limits how many tokens can be used for lorebook entries. Scan depth determines how many recent messages to scan for lorebook keywords. When use_example_messages is true, the character's example dialogue is included in the prompt.

### Lorebook Settings

```yaml
lorebook:
  enabled: true
  case_sensitive: false
  match_whole_words: true
  recursive_scanning: false
  max_recursion_depth: 3
```

These settings control how keywords trigger lorebook entries. Case sensitivity affects matching behavior. The match_whole_words option prevents substring matches (set to false for non-English text). Recursive scanning allows triggered entries to activate additional entries based on their content.

### Application Settings

```yaml
data_directory: ~/.tav
user_name: You
theme: dark
debug: false
autosave_interval: 0
```

The data_directory contains all characters, chats, and lorebooks. User name appears in conversation history. Theme controls UI colors (dark or light). Debug mode enables verbose logging. Autosave interval of 0 means save after every message (positive values set seconds between saves).

You can edit settings.yaml manually or use the in-app settings editor (accessible via the character select screen or settings keybinding).

## Character Cards

Tav uses the SillyTavern V2 character card format, which stores character information in PNG files as base64-encoded JSON in the image metadata. This format allows sharing characters as image files while preserving all personality data, dialogue examples, and embedded lorebooks.

### Creating Character Cards

Character cards must be PNG images with character data embedded in the `chara` metadata field. You can create cards using:

- SillyTavern's character editor (exports V2 cards)
- Character creation websites (check format compatibility)
- Manual creation using the data format specification

The V2 format includes these fields:

- `name`: Character display name
- `description`: Physical appearance and background
- `personality`: Traits and speaking style
- `scenario`: Context for the interaction
- `first_mes`: Initial greeting message
- `mes_example`: Example dialogue demonstrating format
- `system_prompt`: Custom system prompt override (optional)
- `post_history_instructions`: Instructions after chat history (optional)
- `alternate_greetings`: Additional opening messages (optional)
- `tags`: Categories for organization (optional)
- `character_book`: Embedded lorebook entries (optional)

### Finding Characters

You can find SillyTavern-compatible character cards on:

- Chub.ai (character sharing platform)
- Character card creator communities
- The SillyTavern Discord server

Download the PNG file and import it with `tav import character.png`. Tav automatically validates the format and converts V1 cards to V2 if needed.

### Lorebooks in Character Cards

Characters can include embedded lorebooks in the `character_book` field. These entries define locations, relationships, objects, or events that should be mentioned when relevant keywords appear in conversation. Each entry contains trigger keywords, the text to inject, priority for budget management, and insertion order. Embedded lorebooks activate automatically when you chat with the character.

## Commands Reference

All slash commands are case-insensitive and must be typed at the beginning of a message. Type `/help` in a chat to see the complete list with descriptions.

| Command | Arguments | Description |
|---------|-----------|-------------|
| `/help` | None | Display all commands with usage information |
| `/provider` | Provider name | Switch AI provider (openai, anthropic, google, deepseek, compatible) |
| `/model` | Model name | Change the model for current provider |
| `/endpoint` | URL | Set API endpoint for compatible mode |
| `/providers` | None | List all available providers |
| `/models` | None | List models for current provider |
| `/regen` | None | Regenerate last AI response as new swipe |
| `/retry` | None | Retry generating last response (overwrites current swipe) |
| `/clear` | None | Start fresh conversation (saves current first) |
| `/export` | Format (optional) | Export chat to markdown, txt, or json (default: markdown) |
| `/stats` | None | Show token usage statistics for conversation |
| `/lore` | None | Display currently active lorebook entries |

Examples:

```
/provider anthropic
/model claude-3-opus-20240229
/export markdown
/stats
```

## Keybindings

All keybindings work globally within the chat interface unless otherwise noted.

### Navigation
| Key | Action |
|-----|--------|
| Enter | Send message |
| Ctrl+C | Exit application (saves conversation) |
| F1 | Show help overlay with all commands and shortcuts |

### Swipes (Alternative Responses)
| Key | Action |
|-----|--------|
| Ctrl+R | Regenerate last AI response (creates new swipe) |
| Ctrl+N | Generate new swipe for current message |
| Left Arrow | View previous swipe |
| Right Arrow | View next swipe |

### Settings and Interface
| Key | Action |
|-----|--------|
| Ctrl+S | Open settings editor (when in settings screen) |
| Esc | Close modal screens (help, settings, character select) |
| Up/Down Arrows | Scroll conversation history |

## Supported Providers

Each provider has different models available and requires specific setup. Context limits vary by model.

### OpenAI

**Setup**: Obtain an API key from https://platform.openai.com/api-keys

**Models**:
- `gpt-4` - Most capable model (8K context)
- `gpt-4-turbo-preview` - Extended context version (128K context)
- `gpt-3.5-turbo` - Faster, less expensive (16K context)
- `o1-preview` - Reasoning model (128K context)

**Configuration**:
```yaml
api:
  provider: openai
  openai_key: "sk-..."
  model: gpt-4-turbo-preview
```

**Environment Variable**: `OPENAI_API_KEY`

### Anthropic

**Setup**: Get an API key from https://console.anthropic.com/

**Models**:
- `claude-3-opus-20240229` - Most capable (200K context)
- `claude-3-sonnet-20240229` - Balanced performance (200K context)
- `claude-3-haiku-20240307` - Fastest, most affordable (200K context)

**Configuration**:
```yaml
api:
  provider: anthropic
  anthropic_key: "sk-ant-..."
  model: claude-3-opus-20240229
```

**Environment Variable**: `ANTHROPIC_API_KEY`

### Google

**Setup**: Create an API key at https://makersuite.google.com/app/apikey

**Models**:
- `gemini-1.5-pro` - Advanced capabilities (2M context)
- `gemini-pro` - Standard model (32K context)

**Configuration**:
```yaml
api:
  provider: google
  google_key: "..."
  model: gemini-1.5-pro
```

**Environment Variable**: `GOOGLE_API_KEY`

### DeepSeek

**Setup**: Register at https://platform.deepseek.com/ for an API key

**Models**:
- `deepseek-chat` - General conversation (64K context)
- `deepseek-coder` - Code-focused (16K context)

**Configuration**:
```yaml
api:
  provider: deepseek
  deepseek_key: "..."
  model: deepseek-chat
```

**Environment Variable**: `DEEPSEEK_API_KEY`

### OpenAI-Compatible (Local Models)

**Setup**: Run a local model server that implements the OpenAI API format. Compatible servers include vLLM, Ollama with OpenAI compatibility mode, text-generation-webui with the OpenAI extension, and LocalAI.

**Configuration**:
```yaml
api:
  provider: compatible
  compatible_endpoint: "http://localhost:8000/v1"
  compatible_key: ""  # Usually not needed for local servers
  model: "your-model-name"
```

**Example with Ollama**:
```bash
# Start Ollama with OpenAI compatibility
ollama serve

# Configure Tav
tav chat alice --provider compatible --endpoint http://localhost:11434/v1 --model llama2
```

**Example with vLLM**:
```bash
# Start vLLM server
python -m vllm.entrypoints.openai.api_server --model meta-llama/Llama-2-7b-chat-hf

# Configure Tav
tav chat alice --provider compatible --endpoint http://localhost:8000/v1 --model meta-llama/Llama-2-7b-chat-hf
```

No API key is required for local servers. The endpoint should include the `/v1` suffix.

## File Structure

Tav stores all data in `~/.tav/` by default (configurable in settings). This directory contains subdirectories for different data types.

```
~/.tav/
├── settings.yaml           # Application configuration
├── characters/             # Character PNG files
│   ├── alice.png
│   ├── gandalf.png
│   └── sherlock.png
├── chats/                  # Conversation histories (JSONL format)
│   ├── alice/
│   │   ├── alice-2024-01-15@14h30m00s.jsonl
│   │   └── alice-2024-01-16@09h15m22s.jsonl
│   ├── gandalf/
│   │   └── gandalf-2024-01-15@18h20m45s.jsonl
│   └── sherlock/
│       └── sherlock-2024-01-14@21h05m10s.jsonl
└── lorebooks/              # Standalone lorebook JSON files
    ├── fantasy_world.json
    └── scifi_universe.json
```

Character files in the characters directory are PNG images with embedded character data. Each character has a subdirectory in chats containing JSONL files for individual conversations. File names include timestamps to identify when each chat began.

Chat files use JSONL (JSON Lines) format where each line is a complete JSON object. The first line contains conversation metadata (user name, character name, creation date). Subsequent lines are individual messages, including all swipes and generation metadata.

Lorebook files are standalone JSON containing world information entries. These can be referenced by characters or loaded manually. Character cards can also have embedded lorebooks in the character_book field, which do not appear as separate files.

You can back up your data by copying the entire ~/.tav directory. To migrate to a different machine, copy this directory and ensure settings.yaml has correct paths and API keys.

## Troubleshooting

### API Key Not Found

**Error**: "API key not configured" or authentication failures.

**Solution**: Verify your API key is set either in settings.yaml or as an environment variable. For OpenAI, check that `OPENAI_API_KEY` is exported or `openai_key` is set in the config file. Keys should not have quotes when exported as environment variables:

```bash
export OPENAI_API_KEY=sk-your-key-here
```

Run `tav config --show` to check if the key is configured (the command shows whether a key is present without displaying the actual value).

### Character Not Found

**Error**: "Character 'name' not found" when running `tav chat name`.

**Solution**: List available characters with `tav list` to see installed character names. Character names are case-insensitive but must match the filename (without .png). To import a new character:

```bash
tav import path/to/character.png
```

This copies the character to your characters directory with a sanitized filename based on the character's name field.

### Streaming Fails or Timeouts

**Error**: Streaming stops, timeout errors, or incomplete responses.

**Solution**: Check your internet connection and API service status. Tav uses a 30-second timeout for API requests. For local models via compatible mode, verify the server is running and the endpoint URL is correct (should end with `/v1`). Test the endpoint separately:

```bash
curl http://localhost:8000/v1/models
```

If using OpenAI-compatible local servers, ensure they support streaming responses (most do, but confirm in server documentation).

### Token Limit Exceeded

**Error**: Responses become incoherent or API returns errors about context length.

**Solution**: The status bar shows token usage with color coding. Red (over 80%) means you are approaching the limit. To reduce token usage:

- Use `/clear` to start a fresh conversation
- Reduce `context.lorebook_budget` in settings to use fewer lorebook entries
- Decrease `context.scan_depth` to scan fewer messages for keywords
- Set `context.use_example_messages: false` to exclude character examples
- Switch to a model with larger context (for example, GPT-4 Turbo has 128K vs GPT-4's 8K)

The `/stats` command shows detailed token usage breakdown.

### Lorebook Entries Not Activating

**Error**: Expected lorebook entries do not appear in context.

**Solution**: Verify the lorebook is enabled in settings (`lorebook.enabled: true`). Check that keywords are spelled correctly and appear in recent messages (within `scan_depth` messages). Use `/lore` to see currently active entries and their trigger keywords. For case-sensitive matching, ensure `lorebook.case_sensitive` is set appropriately. Keywords must match whole words by default; set `lorebook.match_whole_words: false` for substring matching.

Regex patterns must use the `/pattern/flags` format (for example, `/magic|spell/i` for case-insensitive matching of "magic" or "spell").

### Import Fails for Character PNG

**Error**: "Invalid character data format" or "No character data found" when importing.

**Solution**: Verify the PNG is a valid character card (not just a regular image). Character cards have JSON data embedded in the 'chara' metadata field as base64-encoded text. Files exported from SillyTavern or proper character creation tools include this automatically. Regular PNG images cannot be imported as characters.

Try opening the PNG in SillyTavern first to verify it loads correctly there. If it works in SillyTavern but not Tav, this may indicate a format issue worth reporting.

### Settings Not Persisting

**Error**: Changes to settings reset after restarting Tav.

**Solution**: Verify you have write permissions for `~/.tav/settings.yaml`. Check that the file is not set to read-only. Settings changes made via the in-app settings editor save immediately. Manual edits to settings.yaml apply on next launch.

If multiple Tav instances run simultaneously, the last one to exit may overwrite settings. Exit all instances and restart to ensure clean state.

### Getting Help

If you encounter issues not covered here:

1. Check the help overlay in the application (press F1)
2. Review settings.yaml for configuration errors
3. Run `tav config --show` to verify setup
4. Check provider status pages for API outages
5. Review console output for error messages

For bugs or feature requests, file an issue on the GitHub repository with:
- Steps to reproduce the problem
- Expected vs actual behavior
- Output from `tav config --show` (redact API keys)
- Any error messages from the console

## Contributing

Contributions are welcome. The codebase follows these conventions:

- Python 3.11 or newer required
- Type hints on all functions and class methods
- Docstrings (Google style) on all modules, classes, and functions
- Pydantic models for all data structures
- Async/await for I/O operations
- Single Responsibility Principle for modules and functions

The project structure separates concerns into clear modules:
- `models/`: Pydantic data models
- `storage/`: File I/O (characters, chats, config, lorebooks)
- `api/`: Provider implementations for AI services
- `prompt/`: Prompt construction and lorebook integration
- `ui/`: Textual-based user interface
- `utils/`: Utility functions (tokenizers, commands)

Before submitting changes:

1. Ensure all new code has type hints and docstrings
2. Follow existing code style and patterns
3. Test changes with multiple providers
4. Verify character import and chat persistence work correctly

Run the development version:

```bash
git clone https://github.com/yourusername/tav.git
cd tav
pip install -e .
tav chat character_name
```

This installs in editable mode, so code changes apply immediately without reinstalling.

## License

MIT License

Copyright (c) 2024

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
