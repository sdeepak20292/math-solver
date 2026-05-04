import re


_SUPERSCRIPT_MAP = str.maketrans(
    {
        "²": "^2",
        "³": "^3",
        "⁴": "^4",
        "⁵": "^5",
        "⁶": "^6",
        "⁷": "^7",
        "⁸": "^8",
        "⁹": "^9",
        "⁰": "^0",
        "¹": "^1",
    }
)


def _basic_symbol_cleanup(text: str) -> str:
    cleaned = str(text or "")
    cleaned = cleaned.replace("×", "*")
    cleaned = cleaned.replace("÷", "/")
    cleaned = cleaned.replace("−", "-")
    cleaned = cleaned.replace("π", "pi")
    cleaned = cleaned.replace("∪", " union ")
    cleaned = cleaned.replace("∩", " intersection ")
    cleaned = cleaned.replace("⊆", " subseteq ")
    cleaned = cleaned.replace("⊂", " subset ")
    cleaned = cleaned.replace("√", "sqrt")
    cleaned = cleaned.replace("≤", "<=")
    cleaned = cleaned.replace("≥", ">=")
    cleaned = cleaned.translate(_SUPERSCRIPT_MAP)
    return cleaned


def _cleanup_latex(text: str) -> str:
    cleaned = text
    cleaned = re.sub(r"\\left|\\right", "", cleaned)
    cleaned = cleaned.replace("\\cdot", "*")
    cleaned = cleaned.replace("\\times", "*")
    cleaned = cleaned.replace("\\div", "/")
    cleaned = cleaned.replace("\\pi", "pi")
    cleaned = cleaned.replace("\\theta", "theta")
    cleaned = cleaned.replace("\\sin", "sin")
    cleaned = cleaned.replace("\\cos", "cos")
    cleaned = cleaned.replace("\\tan", "tan")
    cleaned = cleaned.replace("\\log", "log")
    cleaned = cleaned.replace("\\ln", "ln")
    cleaned = cleaned.replace("\\sqrt", "sqrt")
    cleaned = cleaned.replace("\\int", "integrate ")
    cleaned = cleaned.replace("\\frac", "frac")
    cleaned = cleaned.replace("$", " ")
    cleaned = cleaned.replace("{", "(").replace("}", ")")

    def frac_replacer(match: re.Match[str]) -> str:
        numerator = match.group(1).strip()
        denominator = match.group(2).strip()
        return f"(({numerator})/({denominator}))"

    cleaned = re.sub(r"frac\s*\(([^()]+)\)\s*\(([^()]+)\)", frac_replacer, cleaned)
    cleaned = re.sub(r"\\?frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", frac_replacer, cleaned)
    return cleaned


def _insert_prompt_spaces(text: str) -> str:
    repaired = text
    repaired = re.sub(r"([.?!])([A-Za-z])", r"\1 \2", repaired)
    repaired = re.sub(
        r"(?i)(solve|find|evaluate|differentiate|integrate|equation|expression|integral|derivative)(?=[A-Za-z])",
        r"\1 ",
        repaired,
    )
    repaired = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", repaired)
    return repaired


def _strip_prompt_prefix(text: str) -> str:
    stripped = _insert_prompt_spaces(text.strip())
    stripped = re.sub(r"^\s*\d+\s*[\.\)]?\s*", "", stripped)
    stripped = re.sub(
        r"^(solve|find|evaluate|differentiate|integrate)\s+(the\s+)?(equation|expression|integral|derivative)?\s*",
        "",
        stripped,
        flags=re.IGNORECASE,
    )
    return stripped.strip()


def _extract_math_focus(text: str) -> str:
    cleaned = _strip_prompt_prefix(text)

    equation_match = re.search(
        r"([A-Za-z0-9_().+\-*/=^,\s]+=[A-Za-z0-9_().+\-*/=^,\s]+)",
        cleaned,
    )
    if equation_match:
        return equation_match.group(1).strip()

    expression_match = re.search(
        r"((?:differentiate|integrate|solve|find)\s+[A-Za-z0-9_().+\-*/^,\s]+)",
        cleaned,
        flags=re.IGNORECASE,
    )
    if expression_match:
        return expression_match.group(1).strip()

    expr_match = re.search(r"([A-Za-z0-9_().+\-*/^,\s]+)", cleaned)
    if expr_match:
        return expr_match.group(1).strip()

    return cleaned


def _repair_common_math_ocr(text: str) -> str:
    repaired = text

    repaired = re.sub(r"([xyabct])(\d)(?=[+\-)= ]|$)", r"\1^\2", repaired, flags=re.IGNORECASE)
    repaired = re.sub(r"(\d)([a-zA-Z])", r"\1*\2", repaired)
    repaired = re.sub(r"(?<=\d)\s+(?=[a-zA-Z])", "*", repaired)
    repaired = re.sub(r"(?<=[A-Za-z)])(?=\()", "*", repaired)

    repaired = re.sub(r"\bO\b", "0", repaired)
    repaired = re.sub(r"(?<=\d)O(?=\d)", "0", repaired)

    repaired = re.sub(r"\s*=\s*", " = ", repaired)
    repaired = re.sub(r"\s*([+\-*/^(),])\s*", r" \1 ", repaired)
    repaired = re.sub(r"\s+", " ", repaired).strip()
    return repaired


def normalize_question_text(text: str) -> str:
    normalized = _basic_symbol_cleanup(text)
    normalized = _cleanup_latex(normalized)
    normalized = _extract_math_focus(normalized)
    normalized = _repair_common_math_ocr(normalized)
    normalized = normalized.strip(" .,:;")
    return normalized


def collect_normalization_warnings(raw_text: str, normalized_text: str) -> list[str]:
    warnings: list[str] = []
    if not raw_text.strip():
        warnings.append("No text could be extracted from the image.")
    if raw_text != normalized_text:
        warnings.append("The extracted text was normalized before review.")
    if raw_text and not normalized_text:
        warnings.append("OCR text was detected, but no math expression could be isolated confidently.")
    return warnings
