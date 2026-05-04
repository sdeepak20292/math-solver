import re

from app.core.config import MODEL_REGISTRY
from app.services.llm_client.llm_client import call_llm

ALLOWED = (
    "Arithmetic",
    "Algebra",
    "Calculus",
    "Geometry",
    "Sets",
    "Word Problem",
    "Trigonometry",
)


_TRIG_PATTERN = re.compile(
    r"\b(sin|cos|tan|cot|sec|csc|asin|acos|atan|arcsin|arccos|arctan)\b",
    re.IGNORECASE,
)
_SETS_PATTERN = re.compile(
    r"(\{[^{}]*\}|\bsubset\b|\bsubseteq\b|\bunion\b|\bintersection\b|\bcomplement\b|\bn\([A-Z]|\bpower set\b|\buniversal set\b|')",
    re.IGNORECASE,
)
_CALCULUS_PATTERN = re.compile(
    r"\b(differentiate|derivative|d/d[a-zA-Z]|dy/d[a-zA-Z]|f' ?\(|slope of tangent|integrate|integral|antiderivative)\b",
    re.IGNORECASE,
)
_ALGEBRA_PATTERN = re.compile(
    r"[a-zA-Z].*=|=.*[a-zA-Z]|[a-zA-Z]\s*[\^+\-*/()]|\d[a-zA-Z]",
    re.IGNORECASE,
)


def _looks_trigonometry(question: str) -> bool:
    return bool(_TRIG_PATTERN.search(question))


def _looks_sets(question: str) -> bool:
    return bool(_SETS_PATTERN.search(question))


def _looks_calculus(question: str) -> bool:
    return bool(_CALCULUS_PATTERN.search(question))


def _looks_algebra(question: str) -> bool:
    if _looks_trigonometry(question) or _looks_calculus(question) or _looks_sets(question):
        return False
    return bool(_ALGEBRA_PATTERN.search(question))


def classify(question: str) -> str:
    prompt = f"""
    You are a strict classifier.

    Choose ONLY ONE from:
    Arithmetic, Algebra, Calculus, Geometry, Sets, Word Problem, Trigonometry

    Question: {question}

    Output ONLY the category name. No explanation.
    """

    result = call_llm(MODEL_REGISTRY["classifier"], prompt).strip()

    # Normalize output
    for label in ALLOWED:
        if label.lower() in result.lower():
            return label

    # Deterministic fallback: trig expressions should not go to generic fallback.
    if _looks_trigonometry(question):
        return "Trigonometry"
    if _looks_sets(question):
        return "Sets"
    if _looks_calculus(question):
        return "Calculus"
    if _looks_algebra(question):
        return "Algebra"

    return "Fallback"
