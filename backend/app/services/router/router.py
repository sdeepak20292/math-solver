from __future__ import annotations

from app.core.config import MODEL_REGISTRY
from app.services.explain.classifier import classify
from app.services.explain.explanation import (
    generate_explanation,
    generate_structured_explanation,
)
from app.services.llm_client.llm_client import call_llm
from app.services.solve.calculus.derivates import solve_derivative
from app.services.solve.calculus.integrals import (
    looks_like_integration,
    solve_integral,
)
from app.services.solve.sets_solver import solve_sets
from app.services.solve.solver import solve_algebra
from app.services.solve.trignometry.trig_parserer import parse_trig_question
from app.services.solve.trignometry.trig_solver import solve_trig
import app.services.explain.get_steps as get_steps


def route_question(question: str):
    category = classify(question)

    if category == "Arithmetic":
        try:
            answer = str(eval(question))
        except Exception:
            answer = call_llm(MODEL_REGISTRY["arithmetic_fallback"], question)
        steps = []

    elif category == "Algebra":
        answer = solve_algebra(question)
        if "Error" in answer:
            answer = call_llm(MODEL_REGISTRY["algebra_fallback"], question)
        steps = []

    elif category == "Calculus":
        if looks_like_integration(question):
            answer, steps = solve_integral(question)
        else:
            answer, steps = solve_derivative(question)
        if answer.startswith("Error"):
            answer = call_llm(MODEL_REGISTRY["fallback"], question)
            steps = []

    elif category == "Sets":
        answer, steps = solve_sets(question)
        if answer.startswith("Error"):
            answer = call_llm(MODEL_REGISTRY["fallback"], question)
            steps = []

    elif category == "Trigonometry":
        payload = parse_trig_question(question)
        answer, steps = solve_trig(question, payload)
        if answer.startswith("Error") or answer.startswith("No real"):
            answer = call_llm(MODEL_REGISTRY["fallback"], question)
            steps = []

    elif category == "Word Problem":
        answer = call_llm(MODEL_REGISTRY["word_problem"], question)
        steps = []

    else:
        answer = call_llm(MODEL_REGISTRY["fallback"], question)
        steps = []

    structured = generate_structured_explanation(question, answer, steps=steps)
    if structured:
        answer = structured.get("answer", answer)
        explanation = structured.get("explanation", "")
        steps = structured.get("steps", steps) or []
    else:
        explanation = generate_explanation(question, answer, steps=steps)
        if not steps:
            steps, _ = get_steps.extract_steps_and_details(explanation)

    return {
        "category": category,
        "answer": answer,
        "explanation": explanation,
        "steps": steps,
    }
