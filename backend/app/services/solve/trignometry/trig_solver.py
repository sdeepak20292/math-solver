# app/services/trig_solver.py
#
# Deterministic trigonometry solver — no LLM involved here.
# Uses SymPy (already a dep via solver.py) and mpmath for numeric fallback.
#
# Entry point used by router.py:
#   from app.services.trig_solver import solve_trig
#   answer, steps = solve_trig(question)   # question is the raw string
#
# solve_trig() returns (answer_str, steps_list) where:
#   answer_str  — human-readable exact answer(s), e.g. "x = π/6, 5π/6"
#   steps_list  — list of dicts [{step, operation, expression}] for explanation

from __future__ import annotations

import math
import re
from typing import Optional

import sympy as sp
from sympy import (
    N, S, Interval, Rational,
    cos, cot, csc, pi, sec, simplify, sin,
    solve, solveset, sqrt, symbols, sympify, tan, trigsimp,
    latex as sp_latex,
)
from sympy import FiniteSet, ImageSet, Union


# ── helpers ───────────────────────────────────────────────────────────────────

_TRIG_LOCALS = {
    "sin": sin, "cos": cos, "tan": tan,
    "cot": cot, "sec": sec, "csc": csc, "cosec":csc,
    "pi": pi, "sqrt": sqrt, "E": S.Exp1,
    "Rational": Rational,
}

def _parse(expr_str: str, var: sp.Symbol) -> sp.Expr:
    """Parse a sympy expression string safely."""
    local = {**_TRIG_LOCALS, str(var): var}
    # auto-insert * for patterns like 2x, 3sin
    expr_str = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr_str)
    return sympify(expr_str, locals=local)


def _expand_set(sol_set, lo: sp.Expr, hi: sp.Expr) -> list[sp.Expr]:
    """Flatten a SymPy solution set into concrete values within [lo, hi]."""
    out = []
    cls = type(sol_set).__name__
    lo_num = float(N(lo))
    hi_num = float(N(hi))

    if cls == "EmptySet" or getattr(sol_set, "is_empty", False):
        return []

    if isinstance(sol_set, FiniteSet):
        return [
            s for s in sol_set
            if lo_num - 1e-9 <= float(N(s)) <= hi_num + 1e-9
        ]

    if isinstance(sol_set, ImageSet):
        for n in range(-5, 6):
            try:
                c = sol_set.lamda(n)
                cv = float(N(c))
                if lo_num - 1e-9 <= cv <= hi_num + 1e-9:
                    out.append(simplify(c))
            except Exception:
                pass
        return out

    if isinstance(sol_set, Union):
        for sub in sol_set.args:
            out.extend(_expand_set(sub, lo, hi))
        return out

    return []


def _dedup(sols: list[sp.Expr]) -> list[sp.Expr]:
    seen, result = [], []
    for s in sorted(sols, key=lambda s: float(N(s))):
        k = round(float(N(s)), 7)
        if k not in seen:
            seen.append(k)
            result.append(s)
    return result


def _numerical_roots(
    expr: sp.Expr, var: sp.Symbol, lo: float, hi: float, n: int = 8000
) -> list[sp.Expr]:
    """Sign-change bisection fallback for expressions SymPy can't solve symbolically."""
    try:
        import numpy as np
        f = sp.lambdify(var, expr, "numpy")
        xs = np.linspace(lo, hi, n)
        ys = f(xs)
        roots = []
        for i in range(len(ys) - 1):
            if np.isnan(ys[i]) or np.isnan(ys[i + 1]):
                continue
            if ys[i] * ys[i + 1] < 0:
                a, b = xs[i], xs[i + 1]
                for _ in range(60):
                    mid = (a + b) / 2
                    if f(a) * f(mid) < 0:
                        b = mid
                    else:
                        a = mid
                roots.append(sp.Float(round((a + b) / 2, 8)))
        return roots
    except Exception:
        return []


# ── core solver ───────────────────────────────────────────────────────────────

def _solve_equation(
    lhs_str: str,
    rhs_str: str,
    var_name: str,
    dom_start_str: str,
    dom_end_str: str,
) -> tuple[list[sp.Expr], list[dict]]:
    """
    Solve lhs = rhs for var_name on [dom_start, dom_end].
    Returns (solutions, steps).
    """
    var = symbols(var_name, real=True)
    lhs = _parse(lhs_str, var)
    rhs = _parse(rhs_str, var)
    combined = lhs - rhs                         # f(x) = 0 form
    dom_start = _parse(dom_start_str, var)
    dom_end   = _parse(dom_end_str,   var)
    domain    = Interval(dom_start, dom_end)

    steps = []
    solutions: list[sp.Expr] = []

    # Step 1 — write equation
    steps.append({
        "step": 1,
        "operation": "Write the equation",
        "expression": f"{lhs} = {rhs}",
    })

    # Step 2 — rearrange to f(x) = 0
    simplified = trigsimp(simplify(combined))
    steps.append({
        "step": 2,
        "operation": "Rearrange to f(x) = 0",
        "expression": f"{simplified} = 0",
    })

    # ── Strategy A: quadratic-in-trig substitution (MUST run before solveset) ──
    # solveset misses branches for degree-2 trig polynomials like 2sin²x - sinx - 1
    used_sub = False
    for fn in [sin(var), cos(var), tan(var)]:
        u = symbols("u")
        sub_expr = combined.subs(fn, u)
        if sub_expr.free_symbols == {u}:
            try:
                poly = sp.Poly(sub_expr, u)
                if poly.degree() >= 2:
                    u_sols = solve(sub_expr, u)
                    used_sub = True

                    try:
                        factored = sp.factor(sub_expr)
                    except Exception:
                        factored = sub_expr

                    steps.append({
                        "step": len(steps) + 1,
                        "operation": f"Substitute u = {fn} to get an algebraic equation",
                        "expression": f"{factored} = 0",
                    })
                    steps.append({
                        "step": len(steps) + 1,
                        "operation": f"Solve for u",
                        "expression": f"u = {', '.join(str(s) for s in u_sols)}",
                    })

                    for uv in u_sols:
                        back_set = solveset(fn - uv, var, domain=domain)
                        solutions.extend(_expand_set(back_set, dom_start, dom_end))

                    solutions = _dedup(solutions)
                    break
            except Exception:
                pass

    # ── Strategy B: direct solveset (linear / mixed-function equations) ────────
    if not solutions and not used_sub:
        sol_set = solveset(combined, var, domain=domain)
        solutions = _dedup(_expand_set(sol_set, dom_start, dom_end))

    # ── Strategy C: numerical fallback ─────────────────────────────────────────
    if not solutions:
        solutions = _numerical_roots(
            combined, var,
            float(N(dom_start)), float(N(dom_end))
        )
        if solutions:
            steps.append({
                "step": len(steps) + 1,
                "operation": "Exact form not found — solved numerically",
                "expression": f"{var} ≈ {', '.join(str(round(float(N(s)),6)) for s in solutions)}",
            })

    # Step: list solutions
    if solutions:
        steps.append({
            "step": len(steps) + 1,
            "operation": f"Solutions in [{dom_start_str}, {dom_end_str}]",
            "expression": f"{var} = {', '.join(str(s) for s in solutions)}",
        })

    return solutions, steps


def _verify(expr_combined: sp.Expr, var: sp.Symbol, solutions: list[sp.Expr]) -> bool:
    try:
        return all(
            abs(float(N(expr_combined.subs(var, s)))) < 1e-6
            for s in solutions
        )
    except Exception:
        return False


# ── LLM payload → solver call ─────────────────────────────────────────────────

def _solve_from_payload(payload: dict) -> tuple[str, list[dict]]:
    """
    Called with the structured dict that trig_parser.py extracts.
    Returns (answer_str, steps_list).
    """
    ptype = payload.get("problem_type", "equation")

    if ptype == "equation":
        var      = payload.get("variable", "x")
        lhs      = payload.get("expression", "")
        rhs      = payload.get("rhs", "0")
        d_start  = payload.get("domain_start", "0")
        d_end    = payload.get("domain_end", "2*pi")

        solutions, steps = _solve_equation(lhs, rhs, var, d_start, d_end)

        if not solutions:
            return "No real solutions in the given domain.", steps

        # Format: exact + decimal
        parts = []
        for s in solutions:
            exact = str(s)
            try:
                dec = round(float(N(s)), 5)
                parts.append(f"{exact}  ≈  {dec}")
            except Exception:
                parts.append(exact)

        answer = f"{var} = " + ",  ".join(parts)
        return answer, steps

    # Other types handled as they are added (identity, triangle, etc.)
    return "Solver for this problem type is coming soon.", []


# ── public entry point (called by router.py) ──────────────────────────────────

def solve_trig(question: str, payload: Optional[dict] = None) -> tuple[str, list[dict]]:
    """
    Main entry point.

    Args:
        question:  raw question string (used as fallback label)
        payload:   structured dict from trig_parser.parse_trig_question()
                   If None, a minimal equation payload is attempted directly.

    Returns:
        (answer_str, steps_list)
    """
    if payload is None:
        # Bare minimum: treat whole question as expression = 0
        payload = {
            "problem_type": "equation",
            "expression": question,
            "rhs": "0",
            "variable": "x",
            "domain_start": "0",
            "domain_end": "2*pi",
        }

    try:
        return _solve_from_payload(payload)
    except Exception as e:
        return f"Error solving trigonometry problem: {e}", []
