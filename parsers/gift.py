import re
from . import Question, Answer, ParseResult, ParseError

def parse_gift(content: str) -> ParseResult:
    """Parse GIFT format quiz."""
    result = ParseResult()
    lines = content.split('\n')
    i = 0

    while i < len(lines):
        line = lines[i].strip()
        i += 1

        # Skip empty lines and comments
        if not line or line.startswith('//'):
            continue

        # Question pattern: ::Title:: Question text {answers}
        match = re.match(r'^::([^:]*?)::(.+)', line)
        if match:
            title = match.group(1).strip()
            question_text = match.group(2).strip()

            # Find the closing brace
            full_question = line
            brace_count = full_question.count('{') - full_question.count('}')

            while brace_count > 0 and i < len(lines):
                full_question += '\n' + lines[i]
                brace_count += lines[i].count('{') - lines[i].count('}')
                i += 1

            # Extract answers block
            answers_match = re.search(r'\{([^}]+)\}', full_question, re.DOTALL)
            if answers_match:
                answers_text = answers_match.group(1).strip()
                question_text = question_text[:answers_match.start() - len(line) + len(match.group(0))].strip()

                # Parse answer options
                question = parse_answer_block(question_text, answers_text)
                if question:
                    result.questions.append(question)
                else:
                    result.errors.append(ParseError(i - 1, "Invalid answer format"))
            else:
                result.errors.append(ParseError(i - 1, "Missing answer block"))

    return result

def parse_answer_block(question_text: str, answers_text: str) -> Question:
    """Parse the answer block and determine question type."""
    answers_text = answers_text.strip()

    # Numerical question: {#answer} or {#answer:tolerance}
    if re.match(r'^#', answers_text):
        return parse_numerical(question_text, answers_text)

    # True/False: {T} or {F}
    if answers_text.upper() in ('T', 'F'):
        return parse_true_false(question_text, answers_text)

    # Short answer/Essay: {} or {=answer1 ~answer2}
    if not any(c in answers_text for c in '=~|'):
        return None  # Empty answer block

    # Multiple choice or short answer
    lines = answers_text.split('\n')
    options = []
    correct_count = 0

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Parse answer line: {=correct, ~wrong, |essay}
        if line.startswith('='):
            text = line[1:].strip()
            options.append(Answer(text=text, correct=True))
            correct_count += 1
        elif line.startswith('~'):
            text = line[1:].strip()
            options.append(Answer(text=text, correct=False))
        elif line.startswith('|'):
            # Essay answer marker
            continue
        else:
            text = line
            options.append(Answer(text=text, correct=False))

    if not options:
        return None

    # Determine question type
    is_multiple_select = correct_count > 1
    question_type = 'multiple_choice'

    if not options:
        return None

    return Question(
        text=question_text,
        type=question_type,
        options=options,
        is_multiple_select=is_multiple_select
    )

def parse_numerical(question_text: str, answers_text: str) -> Question:
    """Parse numerical question."""
    # Format: {#42} or {#42:3} for ±3 tolerance
    match = re.match(r'^#([0-9.]+)(?::([0-9.]+))?$', answers_text)
    if not match:
        return None

    correct = match.group(1)
    tolerance = float(match.group(2)) if match.group(2) else 0.0

    return Question(
        text=question_text,
        type='numerical',
        correct_answer=correct,
        tolerance=tolerance
    )

def parse_true_false(question_text: str, answers_text: str) -> Question:
    """Parse True/False question."""
    is_true = answers_text.upper() == 'T'
    options = [
        Answer(text='True', correct=is_true),
        Answer(text='False', correct=not is_true)
    ]

    return Question(
        text=question_text,
        type='true_false',
        options=options
    )
