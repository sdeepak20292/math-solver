# app/services/trig_parser.py
#
# Parses a raw trig question into a structured dict using your existing
# call_llm() and MODEL_REGISTRY — same pattern as classifier.py.
#
# Usage (in router.py):
#   from app.services.trig_parser import parse_trig_question
#   payload = parse_trig_question(question)   # returns dict
#   answer, steps = solve_trig(question, payload)

from __future__ import annotations

import json
import re

from app.core.config import MODEL_REGISTRY
from app.services.llm_client.llm_client import call_llm


# ── Classifier prompt (reuses MODEL_REGISTRY["classifier"] = mistral) ─────────

_CLASSIFY_PROMPT = """You are a math problem classifier. Output ONLY valid JSON.

Classify this trigonometry problem into exactly one type:
  "equation"  → solve a trig equation       e.g. "solve 2sin²x - 1 = 0"
  "identity"  → prove or verify an identity  e.g. "prove tanx·cosx = sinx"
  "triangle"  → solve a triangle             e.g. "a=5, b=7, C=60 degrees"
  "inverse"   → evaluate inverse trig        e.g. "find arctan(√3)"
  "simplify"  → simplify a trig expression   e.g. "simplify sin²x/sinx"
  "evaluate"  → compute a trig value         e.g. "exact value of cos(135°)"

Output ONLY this JSON (no markdown, no explanation):
{{
  "problem_type": "<type>",
  "confidence": <0.0-1.0>
}}

Problem: {question}"""


# ── Parser prompts — one per problem type ─────────────────────────────────────
# Uses MODEL_REGISTRY["classifier"] = mistral (same model, focused task).
# SymPy syntax rules: sin(x)**2, cos(x), pi, sqrt(3), 2*pi

_PARSE_EQUATION = """You are a math expression extractor. Output ONLY valid JSON.

Convert this trig equation into components using Python/SymPy syntax:
  sin(x)**2  (not sin²x),  pi  (not π),  sqrt(3)  (not √3),  2*pi  (not 2π)

Rules:
- Put everything on the LEFT side; rhs is always "0"
- If the problem says "on [0, 2π]" or a specific range, extract domain_start and domain_end
- If no domain is given, use "0" and "2*pi"
- If problem mentions degrees, still write the expression in radians

Output ONLY this JSON:
{{
  "problem_type": "equation",
  "expression": "<LHS in sympy syntax>",
  "variable": "x",
  "rhs": "0",
  "domain_start": "0",
  "domain_end": "2*pi"
}}

Problem: {question}"""

_PARSE_IDENTITY = """You are a math expression extractor. Output ONLY valid JSON.

Extract both sides of this trig identity using Python/SymPy syntax.

Output ONLY this JSON:
{{
  "problem_type": "identity",
  "lhs": "<left side in sympy syntax>",
  "rhs": "<right side in sympy syntax>",
  "variable": "x"
}}

Problem: {question}"""

_PARSE_TRIANGLE = """You are a math expression extractor. Output ONLY valid JSON.

Extract triangle values. Convention: sides a,b,c are opposite to angles A,B,C.
Use null for unknowns. Angles in degrees.

Output ONLY this JSON:
{{
  "problem_type": "triangle",
  "a": <number or null>,
  "b": <number or null>,
  "c": <number or null>,
  "A": <degrees or null>,
  "B": <degrees or null>,
  "C": <degrees or null>
}}

Problem: {question}"""

_PARSE_INVERSE = """You are a math expression extractor. Output ONLY valid JSON.

Extract the inverse trig function using Python/SymPy syntax.
function must be one of: asin, acos, atan

Output ONLY this JSON:
{{
  "problem_type": "inverse",
  "function": "<asin|acos|atan>",
  "argument": "<sympy expression>",
  "output_in_degrees": false
}}

Problem: {question}"""

_PARSE_SIMPLIFY = """You are a math expression extractor. Output ONLY valid JSON.

Extract the expression to simplify using Python/SymPy syntax.

Output ONLY this JSON:
{{
  "problem_type": "simplify",
  "expression": "<sympy expression>",
  "variable": "x"
}}

Problem: {question}"""

_PARSE_EVALUATE = """You are a math expression extractor. Output ONLY valid JSON.

Extract the trig expression to evaluate. Convert degrees to radians inside the expression.
e.g. sin(75°) → "sin(75*pi/180)"

Output ONLY this JSON:
{{
  "problem_type": "evaluate",
  "expression": "<sympy expression in radians>",
  "exact": true
}}

Problem: {question}"""

_PARSE_PROMPTS = {
    "equation": _PARSE_EQUATION,
    "identity": _PARSE_IDENTITY,
    "triangle": _PARSE_TRIANGLE,
    "inverse":  _PARSE_INVERSE,
    "simplify": _PARSE_SIMPLIFY,
    "evaluate": _PARSE_EVALUATE,
}


# ── JSON extraction helper ────────────────────────────────────────────────────

def _extract_json(raw: str) -> dict:
    """Strip markdown fences and parse the first JSON object found."""
    clean = re.sub(r"```(?:json)?\s*", "", raw).replace("```", "").strip()
    match = re.search(r"\{.*\}", clean, re.DOTALL)
    if match:
        clean = match.group(0)
    return json.loads(clean)


# ── Public entry point ────────────────────────────────────────────────────────

def parse_trig_question(question: str) -> dict:
    """
    Two-stage LLM pipeline using your existing call_llm():
      Stage 1 — classify the trig problem type  (mistral via MODEL_REGISTRY["classifier"])
      Stage 2 — extract structured components   (mistral, same model)

    Returns a dict payload ready for solve_trig() in trig_solver.py.
    Falls back to a safe equation payload if either LLM call fails.
    """

    # ── Stage 1: classify ─────────────────────────────────────────────────────
    problem_type = "equation"   # safe default
    try:
        clf_raw = call_llm(
            MODEL_REGISTRY["classifier"],
            _CLASSIFY_PROMPT.format(question=question),
        )
        clf = _extract_json(clf_raw)
        problem_type = clf.get("problem_type", "equation")
        if problem_type not in _PARSE_PROMPTS:
            problem_type = "equation"
    except Exception:
        pass   # keep default, still try to parse

    # ── Stage 2: parse into structured payload ────────────────────────────────
    parse_prompt = _PARSE_PROMPTS[problem_type].format(question=question)

    try:
        parse_raw = call_llm(
            MODEL_REGISTRY["classifier"],   # reuse same model — focused parsing task
            parse_prompt,
        )
        payload = _extract_json(parse_raw)
        payload["problem_type"] = problem_type   # ensure type is consistent
        return payload

    except Exception:
        # Fallback: return a minimal equation payload so the solver still runs
        return {
            "problem_type": "equation",
            "expression": question,
            "variable": "x",
            "rhs": "0",
            "domain_start": "0",
            "domain_end": "2*pi",
        }