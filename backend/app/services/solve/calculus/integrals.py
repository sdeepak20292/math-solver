import re

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    function_exponentiation,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)


_TRANSFORMATIONS = (
    standard_transformations
    + (
        implicit_multiplication_application,
        convert_xor,
        function_exponentiation,
    )
)

_LOCALS = {
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
    "sec": sp.sec,
    "csc": sp.csc,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "log": sp.log,
    "ln": sp.log,
    "exp": sp.exp,
    "sqrt": sp.sqrt,
    "pi": sp.pi,
    "E": sp.E,
    "e": sp.E,
}

_VAR_PATTERNS = [
    re.compile(r"\bwith respect to\s+([a-zA-Z])\b", re.IGNORECASE),
    re.compile(r"\bw\.?r\.?t\.?\s*([a-zA-Z])\b", re.IGNORECASE),
    re.compile(r"\bd([a-zA-Z])\b", re.IGNORECASE),
]

_PROMPT_PATTERNS = [
    re.compile(r"^\s*find\s+the\s+integral\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*find\s+integral\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*evaluate\s+the\s+integral\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*evaluate\s+integral\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*integral\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*integrate\s+", re.IGNORECASE),
    re.compile(r"^\s*[∫]\s*", re.IGNORECASE),
]

_BOUNDS_PATTERN = re.compile(
    r"\bfrom\s+(?P<lower>.+?)\s+to\s+(?P<upper>.+?)(?:\s+with respect to\s+[a-zA-Z]\b|\s+d[a-zA-Z]\b|\s*$)",
    re.IGNORECASE,
)


def looks_like_integration(question: str) -> bool:
    return bool(
        re.search(r"\b(integrate|integral|antiderivative|∫)\b", question, re.IGNORECASE)
    )


def _extract_variable(question: str) -> str:
    for pattern in _VAR_PATTERNS:
        matches = pattern.findall(question)
        if matches:
            return matches[-1]
    return "x"


def _extract_bounds(question: str) -> tuple[str | None, str | None]:
    match = _BOUNDS_PATTERN.search(question.strip())
    if not match:
        return None, None
    lower = match.group("lower").strip().rstrip(",")
    upper = match.group("upper").strip().rstrip(",")
    return lower, upper


def _strip_prompt_prefix(text: str) -> str:
    cleaned = text.strip().rstrip("?. ")
    for pattern in _PROMPT_PATTERNS:
        cleaned = pattern.sub("", cleaned).strip()
    return cleaned


def _normalize_expression(expr: str) -> str:
    expr = expr.strip().rstrip("?. ")
    expr = expr.replace("π", "pi")
    expr = expr.replace("√", "sqrt")
    expr = expr.replace("[", "(").replace("]", ")")
    expr = re.sub(r"\bintegral\b", "", expr, flags=re.IGNORECASE)
    expr = re.sub(r"\bof\b", "", expr, flags=re.IGNORECASE)
    expr = re.sub(r"\s+", " ", expr).strip()
    return expr


def preprocess_integral_input(
    question: str,
) -> tuple[str, str, str, str | None, str | None]:
    variable = _extract_variable(question)
    lower, upper = _extract_bounds(question)
    extracted = _strip_prompt_prefix(question)
    extracted = re.sub(
        r"\s+(?:with respect to|w\.?r\.?t\.?)\s+[a-zA-Z]\b.*$",
        "",
        extracted,
        flags=re.IGNORECASE,
    ).strip()
    extracted = re.sub(r"\s+d[a-zA-Z]\b", "", extracted, flags=re.IGNORECASE).strip()
    extracted = _BOUNDS_PATTERN.sub("", extracted).strip()
    if not extracted:
        extracted = question

    normalized = _normalize_expression(extracted)
    return extracted, normalized, variable, lower, upper


def _parse_expression(expr: str, variable: str) -> sp.Expr:
    symbol = sp.symbols(variable)
    local_dict = {**_LOCALS, variable: symbol}
    return parse_expr(
        expr,
        local_dict=local_dict,
        transformations=_TRANSFORMATIONS,
        evaluate=True,
    )


def _fmt(expr: sp.Expr) -> str:
    return sp.sstr(sp.simplify(expr))


def _append_preprocess_step(steps: list[dict], original: str, normalized: str) -> None:
    if normalized != original:
        steps.append(
            {
                "step": len(steps) + 1,
                "operation": "Rewrite the integrand in standard form",
                "expression": f"{original} -> {normalized}",
                "explanation": "Convert the input into a clean mathematical form before integrating.",
            }
        )


def _build_indefinite_steps(
    expr: sp.Expr,
    antiderivative: sp.Expr,
    variable: str,
    original: str,
    normalized: str,
) -> list[dict]:
    steps: list[dict] = [
        {
            "step": 1,
            "operation": f"Identify the integrand in terms of {variable}",
            "expression": f"∫({_fmt(expr)}) d{variable}",
            "explanation": f"Start by identifying the expression to integrate with respect to {variable}.",
        }
    ]
    _append_preprocess_step(steps, original, normalized)
    steps.append(
        {
            "step": len(steps) + 1,
            "operation": "Find an antiderivative",
            "expression": f"∫({_fmt(expr)}) d{variable} = {_fmt(antiderivative)}",
            "explanation": "Apply the appropriate integration rule and simplify the antiderivative.",
        }
    )
    steps.append(
        {
            "step": len(steps) + 1,
            "operation": "Add the constant of integration",
            "expression": f"{_fmt(antiderivative)} + C",
            "explanation": "For an indefinite integral, always include the arbitrary constant C.",
        }
    )
    for index, step in enumerate(steps, start=1):
        step["step"] = index
    return steps


def _build_definite_steps(
    expr: sp.Expr,
    antiderivative: sp.Expr,
    value: sp.Expr,
    variable: str,
    lower: sp.Expr,
    upper: sp.Expr,
    original: str,
    normalized: str,
) -> list[dict]:
    steps: list[dict] = [
        {
            "step": 1,
            "operation": "Identify the definite integral",
            "expression": f"∫[{_fmt(lower)} to {_fmt(upper)}] {_fmt(expr)} d{variable}",
            "explanation": "Read the integrand together with its lower and upper limits.",
        }
    ]
    _append_preprocess_step(steps, original, normalized)
    steps.append(
        {
            "step": len(steps) + 1,
            "operation": "Find an antiderivative",
            "expression": f"F({variable}) = {_fmt(antiderivative)}",
            "explanation": "First compute an antiderivative of the integrand.",
        }
    )
    steps.append(
        {
            "step": len(steps) + 1,
            "operation": "Apply the limits",
            "expression": f"F({_fmt(upper)}) - F({_fmt(lower)}) = {_fmt(value)}",
            "explanation": "Evaluate the antiderivative at the upper limit and subtract its value at the lower limit.",
        }
    )
    for index, step in enumerate(steps, start=1):
        step["step"] = index
    return steps


def solve_integral(question: str) -> tuple[str, list[dict]]:
    try:
        original, normalized, variable, lower_raw, upper_raw = preprocess_integral_input(question)
        expr = _parse_expression(normalized, variable)
        var_symbol = sp.symbols(variable)

        if lower_raw is not None and upper_raw is not None:
            lower = _parse_expression(_normalize_expression(lower_raw), variable)
            upper = _parse_expression(_normalize_expression(upper_raw), variable)
            antiderivative = sp.simplify(sp.integrate(expr, var_symbol))
            value = sp.simplify(sp.integrate(expr, (var_symbol, lower, upper)))
            steps = _build_definite_steps(
                expr, antiderivative, value, variable, lower, upper, original, normalized
            )
            return _fmt(value), steps

        antiderivative = sp.simplify(sp.integrate(expr, var_symbol))
        steps = _build_indefinite_steps(expr, antiderivative, variable, original, normalized)
        return f"{_fmt(antiderivative)} + C", steps

    except Exception as e:
        return f"Error solving integral: {e}", []
