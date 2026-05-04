from __future__ import annotations

import json
import re

# app/services/explanation.py
#
# Changes from original:
#   + accepts optional `steps` list (trig solver trace)
#   + when steps are present, prompts the LLM to narrate them (not recompute)
#   + original single-arg signature still works — fully backwards compatible

from app.core.config import MODEL_REGISTRY
from app.services.llm_client.llm_client import call_llm


def generate_explanation(question: str, answer: str, steps: list[dict] | None = None) -> str:
    """
    Generate a student-friendly explanation.

    For trig problems: narrates the deterministic solver's step trace.
    For all other problems: original prompt (unchanged behaviour).

    Args:
        question:  raw question string
        answer:    final answer string
        steps:     optional list of solver steps from trig_solver.solve_trig()
                   each step is {"step": int, "operation": str, "expression": str}
    """

    # ── Trig: narrate solver steps (LLM explains, never recomputes) ────────────
    if steps:
        steps_text = "\n".join(
            f"Step {s['step']} [{s['operation']}]: {s['expression']}"
            for s in steps
        )
        prompt = f"""You are a friendly math tutor explaining a solved math problem.

The answer has already been computed and verified. Your job is to explain
each step clearly in plain English — do NOT recompute anything.

Original question: {question}
Final answer: {answer}

Solver steps:
{steps_text}

Explain each step as if teaching a student. Mention WHY each operation is done.
If substitutions or identities appear, explain the technique used.
Write in plain text, not LaTeX."""

        return call_llm(MODEL_REGISTRY["explanation"], prompt)

    # ── All other categories: original prompt (untouched) ─────────────────────
    prompt = f"""
    Solve the math problem step by step.

    Question: {question}
    Answer: {answer}

    Provide a clear step-by-step explanation like a teacher.
    """
    return call_llm(MODEL_REGISTRY["explanation"], prompt)


def _extract_json_block(raw: str) -> dict:
    clean = re.sub(r"```(?:json)?\s*", "", str(raw)).replace("```", "").strip()
    match = re.search(r"\{.*\}", clean, re.DOTALL)
    if not match:
        raise ValueError("No JSON object found in LLM output.")
    return json.loads(match.group(0))


def generate_structured_explanation(
    question: str,
    answer: str,
    steps: list[dict] | None = None,
) -> dict | None:
    """
    Ask LLM for strict JSON output to avoid fragile regex post-processing.
    Returns None if parsing/validation fails.
    """
    solver_steps = steps or []
    solver_steps_text = "\n".join(
        f'- step={s.get("step")} | operation={s.get("operation")} | expression={s.get("expression")}'
        for s in solver_steps
    )
    context_block = ""
    if solver_steps_text:
        context_block = (
            "Deterministic solver steps are provided below. "
            "Use them as source of truth and do not recompute:\n"
            f"{solver_steps_text}"
        )

    prompt = f"""You are a math tutor. Return ONLY valid JSON, no markdown, no prose outside JSON.

Question: {question}
Given answer: {answer}
{context_block}

Required JSON schema:
{{
  "answer": "<single concise final answer>",
  "explanation": "<short paragraph>",
  "steps": [
    {{
      "step": 1,
      "operation": "<brief action>",
      "expression": "<math expression/result>",
      "explanation": "<why this step is done>"
    }}
  ]
}}

Rules:
- Keep step numbers sequential: 1,2,3...
- answer must be concise and directly solvable output.
- For equation-solving questions, answer may look like "x = ...".
- For differentiation questions, answer should be the derivative expression only.
- For indefinite integration questions, answer should include the constant of integration when appropriate.
- Keep the explanation short and avoid repeating the full solution in prose.
"""
    raw = call_llm(MODEL_REGISTRY["explanation"], prompt)
    try:
        data = _extract_json_block(raw)
    except Exception:
        return None

    if not isinstance(data, dict):
        return None
    if not isinstance(data.get("steps"), list):
        return None

    # Soft normalization
    data["answer"] = str(data.get("answer", answer)).strip()
    data["explanation"] = str(data.get("explanation", "")).strip()
    return data
