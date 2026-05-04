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
    re.compile(r"\bd/d([a-zA-Z])\b", re.IGNORECASE),
]

_PROMPT_PATTERNS = [
    re.compile(r"^\s*find\s+the\s+derivative\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*find\s+derivative\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*differentiate\s+", re.IGNORECASE),
    re.compile(r"^\s*derivative\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*evaluate\s+the\s+derivative\s+of\s+", re.IGNORECASE),
    re.compile(r"^\s*d/d[a-zA-Z]\s*(?:of)?\s*", re.IGNORECASE),
]

_UNARY_RULES = {
    sp.log: ("natural logarithm", lambda u: 1 / u, "d/du(log(u)) = 1/u"),
    sp.sin: ("sine", lambda u: sp.cos(u), "d/du(sin(u)) = cos(u)"),
    sp.cos: ("cosine", lambda u: -sp.sin(u), "d/du(cos(u)) = -sin(u)"),
    sp.tan: ("tangent", lambda u: sp.sec(u) ** 2, "d/du(tan(u)) = sec(u)^2"),
    sp.exp: ("exponential", lambda u: sp.exp(u), "d/du(exp(u)) = exp(u)"),
}


def _extract_variable(question: str) -> str:
    for pattern in _VAR_PATTERNS:
        match = pattern.search(question)
        if match:
            return match.group(1)
    return "x"


def _strip_prompt_prefix(text: str) -> str:
    cleaned = text.strip().rstrip("?. ")
    for pattern in _PROMPT_PATTERNS:
        cleaned = pattern.sub("", cleaned).strip()

    cleaned = re.sub(
        r"\s+(?:with respect to|w\.?r\.?t\.?)\s+[a-zA-Z]\b.*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    return cleaned


def _normalize_expression(expr: str) -> str:
    expr = expr.strip().rstrip("?. ")
    expr = expr.replace("π", "pi")
    expr = expr.replace("√", "sqrt")
    expr = expr.replace("[", "(").replace("]", ")")
    expr = re.sub(r"\bderivative\b", "", expr, flags=re.IGNORECASE)
    expr = re.sub(r"\bof\b", "", expr, flags=re.IGNORECASE)
    expr = re.sub(r"\s+", " ", expr).strip()
    return expr


def preprocess_derivative_input(question: str) -> tuple[str, str, str]:
    variable = _extract_variable(question)
    extracted = _strip_prompt_prefix(question)
    if not extracted:
        extracted = question

    normalized = _normalize_expression(extracted)
    return extracted, normalized, variable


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


def _append_preprocess_step(
    steps: list[dict], original_expr: str, normalized_expr: str
) -> None:
    if normalized_expr != original_expr:
        steps.append(
            {
                "step": len(steps) + 1,
                "operation": "Rewrite the expression in standard form",
                "expression": f"{original_expr} -> {normalized_expr}",
                "explanation": "Convert the input into a clean mathematical form before differentiating.",
            }
        )


def _build_chain_rule_steps(expr: sp.Expr, variable: str) -> list[dict] | None:
    if len(expr.args) != 1 or expr.func not in _UNARY_RULES:
        return None

    inner = expr.args[0]
    if not inner.has(sp.symbols(variable)):
        return None

    rule_name, outer_derivative_fn, rule_text = _UNARY_RULES[expr.func]
    inner_derivative = sp.diff(inner, sp.symbols(variable))
    outer_derivative = outer_derivative_fn(inner)
    combined = sp.simplify(outer_derivative * inner_derivative)

    return [
        {
            "step": 1,
            "operation": "Identify the outer and inner functions",
            "expression": f"Outer function = {rule_name}, inner function = {_fmt(inner)}",
            "explanation": "This is a composite function, so we use the chain rule.",
        },
        {
            "step": 2,
            "operation": "Differentiate the inner function",
            "expression": f"d/d{variable}({_fmt(inner)}) = {_fmt(inner_derivative)}",
            "explanation": "First find the derivative of the expression inside the function.",
        },
        {
            "step": 3,
            "operation": "Differentiate the outer function",
            "expression": f"{rule_text} -> {_fmt(outer_derivative)}",
            "explanation": "Apply the standard derivative rule for the outer function and keep the inner expression unchanged.",
        },
        {
            "step": 4,
            "operation": "Apply the chain rule and simplify",
            "expression": f"{_fmt(outer_derivative)} * {_fmt(inner_derivative)} = {_fmt(combined)}",
            "explanation": "Multiply the derivative of the outer function by the derivative of the inner function.",
        },
    ]


def _build_power_steps(expr: sp.Expr, variable: str) -> list[dict] | None:
    var_symbol = sp.symbols(variable)
    if expr == var_symbol:
        return [
            {
                "step": 1,
                "operation": f"Differentiate {variable}",
                "expression": f"d/d{variable}({variable}) = 1",
                "explanation": f"The derivative of {variable} with respect to itself is 1.",
            }
        ]

    if expr.is_Number:
        return [
            {
                "step": 1,
                "operation": "Differentiate the constant",
                "expression": f"d/d{variable}({_fmt(expr)}) = 0",
                "explanation": "The derivative of a constant is always 0.",
            }
        ]

    if expr.is_Pow and expr.base == var_symbol and expr.exp.is_number:
        derivative = sp.diff(expr, var_symbol)
        return [
            {
                "step": 1,
                "operation": "Identify the power",
                "expression": f"{_fmt(expr)} = {variable}^{_fmt(expr.exp)}",
                "explanation": "This is a power of the variable, so we use the power rule.",
            },
            {
                "step": 2,
                "operation": "Apply the power rule",
                "expression": f"d/d{variable}({_fmt(expr)}) = {_fmt(derivative)}",
                "explanation": "Bring the exponent in front and reduce the exponent by 1.",
            },
        ]

    return None


def _build_generic_steps(expr: sp.Expr, derivative: sp.Expr, variable: str) -> list[dict]:
    return [
        {
            "step": 1,
            "operation": f"Identify the function in terms of {variable}",
            "expression": f"f({variable}) = {_fmt(expr)}",
            "explanation": f"Start by writing the given expression as a function of {variable}.",
        },
        {
            "step": 2,
            "operation": f"Differentiate with respect to {variable}",
            "expression": f"d/d{variable}({_fmt(expr)}) = {_fmt(derivative)}",
            "explanation": "Apply the appropriate derivative rules and simplify the result.",
        },
    ]


def _build_steps(
    expr: sp.Expr,
    derivative: sp.Expr,
    variable: str,
    original_expr: str,
    normalized_expr: str,
) -> list[dict]:
    steps: list[dict] = []
    _append_preprocess_step(steps, original_expr, normalized_expr)

    specialized_steps = (
        _build_chain_rule_steps(expr, variable)
        or _build_power_steps(expr, variable)
        or _build_generic_steps(expr, derivative, variable)
    )

    for step in specialized_steps:
        step["step"] = len(steps) + 1
        steps.append(step)

    return steps


def solve_derivative(question: str) -> tuple[str, list[dict]]:
    try:
        original_expr, normalized_expr, variable = preprocess_derivative_input(question)
        parsed_expr = _parse_expression(normalized_expr, variable)
        var_symbol = sp.symbols(variable)
        derivative = sp.simplify(sp.diff(parsed_expr, var_symbol))
        steps = _build_steps(
            parsed_expr,
            derivative,
            variable,
            original_expr,
            normalized_expr,
        )
        return _fmt(derivative), steps

    except Exception as e:
        return f"Error solving derivative: {e}", []
