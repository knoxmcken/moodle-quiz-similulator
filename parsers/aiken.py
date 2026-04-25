import re
from . import Question, Answer, ParseResult, ParseError

def parse_aiken(content: str) -> ParseResult:
    """Parse Aiken format quiz."""
    result = ParseResult()
    lines = content.strip().split('\n')
    i = 0

    while i < len(lines):
        # Find question text (first non-empty line that's not an option or ANSWER)
        while i < len(lines) and (not lines[i].strip() or lines[i].strip().startswith('ANSWER:')):
            i += 1

        if i >= len(lines):
            break

        question_text = lines[i].strip()
        i += 1

        # Collect options (lines starting with A), B), C), etc.)
        options = []
        option_pattern = re.compile(r'^([A-Z])\)\s*(.+)$')

        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue

            match = option_pattern.match(line)
            if match:
                letter = match.group(1)
                text = match.group(2)
                options.append((letter, text))
                i += 1
            else:
                break

        # Find ANSWER line
        answer_line = None
        if i < len(lines):
            line = lines[i].strip()
            if line.startswith('ANSWER:'):
                answer_line = line.split(':')[1].strip().upper()
                i += 1

        if not options or not answer_line:
            continue

        # Build question
        answer_options = []
        correct_letter = answer_line

        for letter, text in options:
            is_correct = letter == correct_letter
            answer_options.append(Answer(text=text, correct=is_correct))

        question = Question(
            text=question_text,
            type='multiple_choice',
            options=answer_options,
            is_multiple_select=False
        )

        result.questions.append(question)

    return result
