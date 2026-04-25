from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path
import re

@dataclass
class Answer:
    text: str
    correct: bool = False
    weight: float = 1.0  # For partial credit
    feedback: str = ""

@dataclass
class Question:
    text: str
    type: str  # 'multiple_choice', 'short_answer', 'numerical', 'essay', 'true_false', 'matching', 'cloze'
    options: List[Answer] = field(default_factory=list)  # For MC, T/F, matching
    correct_answer: Optional[str] = None  # For short answer, numerical
    tolerance: float = 0.0  # For numerical answers
    is_multiple_select: bool = False  # For MC with multiple correct answers

@dataclass
class ParseError:
    line: int
    message: str

@dataclass
class ParseResult:
    questions: List[Question] = field(default_factory=list)
    errors: List[ParseError] = field(default_factory=list)

def detect_format(path: str, content: str) -> str:
    """Auto-detect quiz format from file extension and content heuristics."""
    path_lower = path.lower()

    if path_lower.endswith('.xml'):
        return 'moodle_xml'
    elif path_lower.endswith('.gift'):
        return 'gift'
    elif path_lower.endswith('.txt'):
        # Heuristic: check for Aiken format (ANSWER: pattern)
        if re.search(r'^ANSWER:', content, re.MULTILINE):
            return 'aiken'
        return 'gift'  # Default to GIFT for .txt

    # Content-based detection
    if content.strip().startswith('<?xml'):
        return 'moodle_xml'
    if re.search(r'::.*::', content):
        return 'gift'
    if re.search(r'^ANSWER:', content, re.MULTILINE):
        return 'aiken'

    return 'gift'  # Default

def parse(content: str, format: str) -> ParseResult:
    """Parse quiz content based on format."""
    if format == 'gift':
        from .gift import parse_gift
        return parse_gift(content)
    elif format == 'aiken':
        from .aiken import parse_aiken
        return parse_aiken(content)
    elif format == 'moodle_xml':
        from .moodle_xml import parse_moodle_xml
        return parse_moodle_xml(content)
    else:
        return ParseResult(errors=[ParseError(1, f"Unknown format: {format}")])
