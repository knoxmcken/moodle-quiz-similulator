import xml.etree.ElementTree as ET
from . import Question, Answer, ParseResult, ParseError

def parse_moodle_xml(content: str) -> ParseResult:
    """Parse Moodle XML format quiz."""
    result = ParseResult()

    try:
        root = ET.fromstring(content)
    except ET.ParseError as e:
        result.errors.append(ParseError(1, f"XML parsing error: {str(e)}"))
        return result

    # Find all question elements
    for question_elem in root.findall('.//question'):
        qtype = question_elem.get('type', 'unknown')

        try:
            if qtype == 'multichoice':
                question = parse_multichoice(question_elem)
            elif qtype == 'truefalse':
                question = parse_truefalse(question_elem)
            elif qtype == 'shortanswer':
                question = parse_shortanswer(question_elem)
            elif qtype == 'numerical':
                question = parse_numerical(question_elem)
            elif qtype == 'essay':
                question = parse_essay(question_elem)
            elif qtype == 'matching':
                question = parse_matching(question_elem)
            elif qtype == 'cloze':
                question = parse_cloze(question_elem)
            else:
                question = None

            if question:
                result.questions.append(question)
            else:
                result.errors.append(ParseError(0, f"Unsupported question type: {qtype}"))

        except Exception as e:
            result.errors.append(ParseError(0, f"Error parsing question: {str(e)}"))

    return result

def get_text(element, tag_path: str) -> str:
    """Get text content from a nested element."""
    elem = element.find(tag_path)
    if elem is not None:
        text_elem = elem.find('text')
        if text_elem is not None and text_elem.text:
            return text_elem.text
    return ""

def parse_multichoice(question_elem) -> Question:
    """Parse multiple choice question."""
    text = get_text(question_elem, 'questiontext')
    options = []

    for answer_elem in question_elem.findall('answer'):
        answer_text = get_text(answer_elem, '.')
        if not answer_text:
            answer_text = answer_elem.text or ""

        fraction = int(answer_elem.get('fraction', '0'))
        is_correct = fraction > 0

        options.append(Answer(text=answer_text, correct=is_correct))

    # Check if multiple select (more than one answer with positive fraction)
    correct_count = sum(1 for opt in options if opt.correct)
    is_multiple_select = correct_count > 1

    return Question(
        text=text,
        type='multiple_choice',
        options=options,
        is_multiple_select=is_multiple_select
    )

def parse_truefalse(question_elem) -> Question:
    """Parse True/False question."""
    text = get_text(question_elem, 'questiontext')
    options = []

    answers = question_elem.findall('answer')
    for answer_elem in answers:
        answer_text = answer_elem.get('format', '').lower()
        if not answer_text:
            answer_text = get_text(answer_elem, '.')

        fraction = int(answer_elem.get('fraction', '0'))
        is_correct = fraction > 0

        # Extract True/False from answer text or feedback
        if 'true' in answer_text.lower():
            options.append(Answer(text='True', correct=is_correct))
        elif 'false' in answer_text.lower():
            options.append(Answer(text='False', correct=is_correct))

    if not options:
        options = [
            Answer(text='True', correct=False),
            Answer(text='False', correct=False)
        ]

    return Question(
        text=text,
        type='true_false',
        options=options
    )

def parse_shortanswer(question_elem) -> Question:
    """Parse short answer question."""
    text = get_text(question_elem, 'questiontext')

    # Get correct answer(s)
    correct_answer = ""
    for answer_elem in question_elem.findall('answer'):
        fraction = int(answer_elem.get('fraction', '0'))
        if fraction > 0:
            correct_answer = get_text(answer_elem, '.')
            break

    return Question(
        text=text,
        type='short_answer',
        correct_answer=correct_answer
    )

def parse_numerical(question_elem) -> Question:
    """Parse numerical question."""
    text = get_text(question_elem, 'questiontext')

    correct_answer = ""
    tolerance = 0.0

    for answer_elem in question_elem.findall('answer'):
        fraction = int(answer_elem.get('fraction', '0'))
        if fraction > 0:
            correct_answer = get_text(answer_elem, '.')
            tolerance_elem = answer_elem.find('tolerance')
            if tolerance_elem is not None and tolerance_elem.text:
                try:
                    tolerance = float(tolerance_elem.text)
                except:
                    pass
            break

    return Question(
        text=text,
        type='numerical',
        correct_answer=correct_answer,
        tolerance=tolerance
    )

def parse_essay(question_elem) -> Question:
    """Parse essay question."""
    text = get_text(question_elem, 'questiontext')

    return Question(
        text=text,
        type='essay'
    )

def parse_matching(question_elem) -> Question:
    """Parse matching question."""
    text = get_text(question_elem, 'questiontext')
    options = []

    # Moodle matching uses subquestions
    for subq in question_elem.findall('subquestion'):
        subtext = get_text(subq, 'text')
        answer_text = get_text(subq, 'answer')
        if subtext:
            options.append(Answer(text=f"{subtext} → {answer_text}", correct=True))

    return Question(
        text=text,
        type='matching',
        options=options
    )

def parse_cloze(question_elem) -> Question:
    """Parse Cloze (fill-in-the-blank) question."""
    text = get_text(question_elem, 'questiontext')

    return Question(
        text=text,
        type='cloze'
    )
