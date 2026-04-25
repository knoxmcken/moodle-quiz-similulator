# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Moodle Quiz Simulator** — A real-time browser-based tool for Moodle instructors to preview, edit, and test quiz files in multiple formats (GIFT, Aiken, Moodle XML). The tool features a split-view interface: source code editor on the left, live quiz preview on the right. Users can edit in-browser or in an external editor with file-watching synchronization. Two modes are supported: Preview (visual-only) and Student (interactive with answer checking).

## Development Commands

### Setup
```bash
pip install -r requirements.txt
```

### Run the application
```bash
# Start server with a quiz file
python app.py path/to/quiz.gift

# Start server without a quiz (use browser file picker)
python app.py
```

The server runs on `http://localhost:8000`. Modify the port in `app.py:99` if needed.

### Test sample files
Three sample files are available in the `tests/` directory:
- `tests/sample.gift` — Basic GIFT format quiz
- `tests/sample.txt` — Aiken format quiz
- `tests/sample.xml` — Moodle XML format quiz

```bash
python app.py tests/sample.gift
```

## Architecture

### High-Level Flow

```
User Browser
    ↓
Frontend (CodeMirror + Renderer)
    ↓ (WebSocket: bidirectional)
    ↓
FastAPI Backend
    ├─→ WebSocket Manager (manages connections, parses quiz, sends updates)
    └─→ File Watcher (monitors external file changes, broadcasts updates)
    ↓
Format Parsers (GIFT, Aiken, Moodle XML)
    ↓
Quiz data (questions, errors) → sent back to browser
```

### Key Components

#### `app.py` — FastAPI Entry Point
- Serves static files (`index.html`, `renderer.js`)
- Handles REST endpoints for file I/O (`/api/file`, `/api/open`)
- WebSocket endpoint (`/ws`) for real-time communication
- CLI argument parsing for initial file loading
- Initializes file watcher on startup

#### `ws_manager.py` — WebSocket Connection Manager
- Singleton `WebSocketManager` class managing active connections
- Handles `load` and `save` message types from the browser
- Parses quiz content using format-specific parsers
- Broadcasts updates to all connected clients
- Implements `_self_write_flag` to prevent infinite loops when file watcher detects the server's own writes
- Returns `ParseResult` with questions and errors to frontend

**Message Protocol:**
- **Client → Server:** `{type: "load"|"save", content: "..."}` or `{type: "save", path: "..."}`
- **Server → Client:** `{type: "update", questions: [...], errors: [...]}`

#### `watcher.py` — File System Monitoring
- `QuizFileHandler` extends `watchdog.events.FileSystemEventHandler`
- Monitors the directory containing the loaded quiz file
- On `on_modified` event, re-parses the file and broadcasts to connected clients
- Debounces rapid file changes (200ms) to avoid excessive parsing
- Ignores file changes initiated by the server itself (via `_self_write_flag`)

#### `parsers/` — Format-Specific Parsers

**`parsers/__init__.py`:**
- Data structures: `Question`, `Answer`, `ParseError`, `ParseResult`
- `detect_format(path, content)` — Auto-detects format based on filename and content patterns
- `parse(content, format)` — Dispatcher function routing to format-specific parsers

**`parsers/gift.py` — GIFT Format Parser**
- Parses GIFT syntax: `::Title:: Question text {answers}`
- Answer markers: `=correct`, `~wrong`, `#numerical{:tolerance}`, `{T}` or `{F}` for true/false
- Supports multiple-select questions
- Returns `ParseResult` with questions and line-numbered errors

**`parsers/aiken.py` — Aiken Format Parser**
- Simple multiple-choice format
- Questions with A) B) C) D) options followed by `ANSWER: X` line
- Returns single-answer multiple choice questions

**`parsers/moodle_xml.py` — Moodle XML Parser**
- Parses Moodle `<quiz>` XML structure
- Supports question types: `multichoice`, `truefalse`, `shortanswer`, `numerical`, `essay`, `matching`, `cloze`
- Determines correct answers from `fraction` attribute (`>0` = correct)

#### `static/index.html` — Complete Frontend
- **CodeMirror 5 Editor** (CDN-loaded ESM imports)
  - Language mode switching: plain text, XML
  - Debounced onChange (500ms) sends updates to server via WebSocket
  - Syntax highlighting for each format
  
- **Split-View Layout**
  - Left panel: source code editor
  - Right panel: live quiz preview
  
- **Status Bar**
  - File name display
  - Format badge (auto-detected, manually switchable)
  - Live indicator (green dot)
  - Preview/Student mode toggle
  - File picker button for browser-based loading
  
- **Quiz Renderer**
  - Renders all question types: MC (single/multi), T/F, short answer, essay, numerical, matching, cloze
  - Preview mode: visual-only inputs (disabled)
  - Student mode: interactive with answer checking and feedback
  
- **Error Bar**
  - Collapsible display of parse errors with line numbers
  - Click line number to jump to error in editor
  
- **Answer Checking Logic (Student Mode)**
  - Exact string matching for text answers
  - Numerical comparison with tolerance
  - Multiple choice validation
  - Instant per-question feedback + overall score
  - "Try Again" button to reset quiz

#### `static/renderer.js` — Placeholder
Currently unused; rendering logic is inline in `index.html`. Can be extracted here for modularity.

### Real-Time Sync Strategy

1. **In-Browser Edit:** CodeMirror onChange (500ms debounce) → WebSocket `save` → server writes to disk
2. **External Edit:** File watcher detects change → re-parses → WebSocket `update` → browser renders
3. **Conflict Resolution:** External file changes take precedence; in-browser edits are overwritten if file changes externally
4. **Self-Write Prevention:** Server sets `_self_write_flag` when writing to disk; watcher ignores this write to avoid loops

### Supported Question Types

| Type | GIFT | Aiken | Moodle XML |
|---|---|---|---|
| Multiple choice (single) | ✔ | ✔ | ✔ |
| Multiple choice (multi) | ✔ | — | ✔ |
| True/False | ✔ | — | ✔ |
| Short answer | ✔ | — | ✔ |
| Numerical | ✔ | — | ✔ |
| Essay | ✔ | — | ✔ |
| Matching | ✔ | — | ✔ |
| Fill-in-the-blank (Cloze) | ✔ | — | ✔ |

## Known Issues

### Rendering Bug (Critical)
- **Description:** Questions not rendering in preview panel despite file being loaded successfully
- **Symptoms:** File name and format detected correctly, live indicator active, but preview shows "Open or create a quiz file to begin"
- **Root Cause:** Under investigation — could be WebSocket update not sent on file load, parser not processing loaded file, or frontend not receiving/rendering updates
- **Next Steps:** Add debugging to trace message flow from server to client, verify parser output on file load, check WebSocket message reception in browser console

## File Structure

```
moodle-quiz-similulator/
├── app.py                 # FastAPI entry point
├── ws_manager.py          # WebSocket connection management
├── watcher.py             # File system monitoring
├── requirements.txt       # Python dependencies
├── README.md              # User documentation
├── CLAUDE.md              # This file
├── parsers/
│   ├── __init__.py        # Data structures, detect_format(), parse() dispatcher
│   ├── gift.py            # GIFT format parser
│   ├── aiken.py           # Aiken format parser
│   └── moodle_xml.py      # Moodle XML parser
├── static/
│   ├── index.html         # Complete frontend (editor + renderer)
│   └── renderer.js        # Placeholder for renderer logic
├── tests/
│   ├── sample.gift        # Sample GIFT quiz
│   ├── sample.txt         # Sample Aiken quiz
│   └── sample.xml         # Sample Moodle XML quiz
└── examples/
    └── example_quiz_1.gift # Example GIFT quiz
```

## Design Decisions

- **No Build Step:** All frontend dependencies (CodeMirror) are loaded via CDN. Single HTML file served by FastAPI.
- **WebSocket for Real-Time Sync:** Bidirectional, stateful communication allows instant updates in both directions (file → preview and editor → disk).
- **Debouncing:** 500ms for editor onChange, 200ms for file watcher to balance responsiveness with performance.
- **Format Auto-Detection:** File extension checked first, then content patterns (Aiken: `ANSWER:`, GIFT: `::`, XML: `<?xml`).
- **Self-Write Flag:** Prevents infinite loops when file watcher detects changes made by the server itself.
- **CDN-Based CodeMirror:** Simpler setup, no build complexity, but means version is pinned to what the CDN serves.

## Debugging Tips

### Check WebSocket Communication
Open browser DevTools → Network tab, filter by WebSocket → click `/ws` connection to see message flow

### View Parse Results
Check browser console → server logs show parsed questions and any errors

### Test Format Detection
Modify a file's extension or content and observe the format badge change in the status bar

### Monitor File Watcher
Server logs show "Started watching: <dir>" and "File modified: <path>" events

## Next Steps / Future Work

- **Fix rendering bug:** Add comprehensive logging to trace message flow from server to client
- **Extract renderer.js:** Move inline rendering logic from index.html to separate file for modularity
- **Add more question types:** Fill-in-the-blank with multiple blanks, dropdown selection, etc.
- **Improve error messages:** More user-friendly error descriptions for common syntax mistakes
- **Performance optimization:** Cache parsed quizzes, add lazy-loading for large files
