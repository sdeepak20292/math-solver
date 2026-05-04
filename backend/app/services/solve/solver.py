import re

import sympy as sp


def preprocess_expression(expr: str) -> str:
    expr = expr.replace("^", "**")
    expr = re.sub(r"(\d)([a-zA-Z])", r"\1*\2", expr)
    return expr


def solve_algebra(question: str) -> str:
    try:
        x = sp.symbols("x")

        expr = question.replace("=", "-(") + ")"
        expr = preprocess_expression(expr)
        expr = sp.sympify(expr)

        solution = sp.solve(expr, x)
        if not solution:
            return "No solution found."

        formatted = ", ".join(str(sp.simplify(sol)) for sol in solution)
        return f"x = {formatted}"

    except Exception as e:
        return f"Error solving algebra: {str(e)}"
