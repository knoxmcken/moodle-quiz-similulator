# Moodle Quiz Simulator

A real-time browser-based quiz simulator for Moodle instructors. Preview, edit, and test quiz files (GIFT, Aiken, Moodle XML) with instant rendering and feedback.

## Features

- **Real-time Preview** — See quiz changes instantly as you edit
- **Multiple Formats** — Support for GIFT, Aiken, and Moodle XML quiz files
- **Live Sync** — Edit in your favorite editor or in the browser, changes sync automatically
- **Interactive Testing** — Switch between Preview and Student modes to test your quiz
- **Error Detection** — Immediate feedback on parsing errors with line numbers
- **Question Types** — Multiple choice, true/false, short answer, numerical, essay, matching, and more

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### Usage

**Option 1: Open a file directly**

```bash
python app.py path/to/your/quiz.gift
```

Then open `http://localhost:8000` in your browser.

**Option 2: Start the server, then open a file in the browser**

```bash
python app.py
```

Then use the file picker button in the interface to load a quiz file.

## Supported Question Types

| Type | GIFT | Aiken | Moodle XML |
|---|---|---|---|
| Multiple choice | ✔ | ✔ | ✔ |
| True/False | ✔ | — | ✔ |
| Short answer | ✔ | — | ✔ |
| Numerical | ✔ | — | ✔ |
| Essay | ✔ | — | ✔ |
| Matching | ✔ | — | ✔ |
| Fill-in-the-blank | ✔ | — | ✔ |

## File Formats

### GIFT Format

```
::Question Title:: What is the capital of France?{
  =Paris
  ~London
  ~Berlin
  ~Rome
}

::Numerical:: What is 2+2?{#4}

::True/False:: Paris is the capital of France{T}
```

### Aiken Format

```
What is the capital of France?
A) London
B) Paris
C) Berlin
D) Rome
ANSWER: B
```

### Moodle XML

```xml
<?xml version="1.0" encoding="UTF-8"?>
<quiz>
  <question type="multichoice">
    <name><text>Question Title</text></name>
    <questiontext format="html"><text>Question text here</text></questiontext>
    <answer fraction="100"><text>Correct answer</text></answer>
    <answer fraction="0"><text>Wrong answer</text></answer>
  </question>
</quiz>
```

## How It Works

1. **Load a quiz file** — Use the file picker or pass as a command-line argument
2. **Edit** — Make changes in the source panel (left) or external editor
3. **Preview** — See rendered quiz instantly in the preview panel (right)
4. **Test** — Toggle to Student mode and answer questions to test the quiz
5. **Fix** — Errors are shown with line numbers; click to jump to the error

## Architecture

- **Backend** — Python FastAPI with WebSocket support
- **File Watching** — Watchdog monitors the file for external changes
- **Frontend** — CodeMirror 5 editor + custom quiz renderer
- **Real-time Sync** — WebSocket keeps the preview updated automatically

## Troubleshooting

**Port already in use:**
The app uses port 8000 by default. If it's in use, modify the port in the `if __name__ == "__main__"` section of `app.py`.

**File not found:**
Make sure the file path is correct and the file exists. Use absolute paths for best results.

**Quiz not rendering:**
Check the error bar below the editor for parsing errors. Click on errors to navigate to the problematic line.

## Development

To extend the simulator:

- Add new question types in `parsers/` modules
- Enhance the renderer in `static/index.html` (renderQuiz function)
- Modify parsing logic in format-specific parser files

## License

MIT
