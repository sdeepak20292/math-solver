from __future__ import annotations

import re


def _normalize_question(question: str) -> str:
    text = question
    text = text.replace("∪", " union ")
    text = text.replace("∩", " intersection ")
    text = text.replace("⊆", " subseteq ")
    text = text.replace("⊂", " subset ")
    text = text.replace("\\", " difference ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _parse_element(token: str):
    token = token.strip()
    if re.fullmatch(r"-?\d+", token):
        return int(token)
    return token


def _parse_set_literal(raw: str) -> set:
    raw = raw.strip()
    if not raw:
        return set()
    return {_parse_element(part) for part in raw.split(",") if part.strip()}


def _format_set(values: set) -> str:
    def _sort_key(item):
        if isinstance(item, int):
            return (0, item)
        return (1, str(item))

    return "{" + ", ".join(str(item) for item in sorted(values, key=_sort_key)) + "}"


def _extract_named_sets(question: str) -> dict[str, set]:
    sets: dict[str, set] = {}
    for match in re.finditer(r"\b([A-Z])\s*=\s*\{([^{}]*)\}", question):
        sets[match.group(1)] = _parse_set_literal(match.group(2))
    return sets


def _extract_single_cardinalities(question: str) -> dict[str, int]:
    known: dict[str, int] = {}
    for match in re.finditer(r"n\(\s*([A-Z])\s*\)\s*=\s*(-?\d+)", question):
        known[match.group(1)] = int(match.group(2))
    return known


def _extract_pair_cardinalities(question: str) -> dict[tuple[str, str, str], int]:
    known: dict[tuple[str, str, str], int] = {}
    pattern = re.compile(
        r"n\(\s*([A-Z])\s*(union|intersection)\s*([A-Z])\s*\)\s*=\s*(-?\d+)",
        re.IGNORECASE,
    )
    for match in pattern.finditer(question):
        a = match.group(1)
        op = match.group(2).lower()
        b = match.group(3)
        value = int(match.group(4))
        key = tuple(sorted((a, b)))
        known[(key[0], op, key[1])] = value
    return known


def _extract_target_expression(question: str) -> tuple[str, tuple[str, ...]] | None:
    patterns = [
        (r"find\s+([A-Z])\s+union\s+([A-Z])", "union"),
        (r"find\s+([A-Z])\s+intersection\s+([A-Z])", "intersection"),
        (r"find\s+([A-Z])\s+difference\s+([A-Z])", "difference"),
        (r"find\s+([A-Z])\s*-\s*([A-Z])", "difference"),
        (r"is\s+([A-Z])\s+subseteq\s+([A-Z])", "subseteq"),
        (r"is\s+([A-Z])\s+subset\s+([A-Z])", "subset"),
        (r"find\s+complement\s+of\s+([A-Z])", "complement"),
        (r"find\s+n\(\s*([A-Z])\s+union\s+([A-Z])\s*\)", "card_union"),
        (r"find\s+n\(\s*([A-Z])\s+intersection\s+([A-Z])\s*\)", "card_intersection"),
    ]
    for pattern, op in patterns:
        match = re.search(pattern, question, re.IGNORECASE)
        if match:
            return op, match.groups()

    prime_match = re.search(r"find\s+([A-Z])'", question)
    if prime_match:
        return "complement", (prime_match.group(1),)

    return None


def _solve_explicit_set_operation(question: str) -> tuple[str, list[dict]] | None:
    named_sets = _extract_named_sets(question)
    target = _extract_target_expression(question)
    if not target:
        return None

    op, groups = target
    steps: list[dict] = []

    if op in {"union", "intersection", "difference", "subseteq", "subset"}:
        if len(groups) != 2:
            return None
        a_name, b_name = groups
        if a_name not in named_sets or b_name not in named_sets:
            return None
        a_set = named_sets[a_name]
        b_set = named_sets[b_name]
        steps.append(
            {
                "step": 1,
                "operation": "Identify the given sets",
                "expression": f"{a_name} = {_format_set(a_set)}, {b_name} = {_format_set(b_set)}",
                "explanation": "Read the elements of the sets before applying the required operation.",
            }
        )

        if op == "union":
            result = a_set | b_set
            steps.append(
                {
                    "step": 2,
                    "operation": "Take all distinct elements from both sets",
                    "expression": f"{a_name} union {b_name} = {_format_set(result)}",
                    "explanation": "The union contains every element that belongs to at least one of the two sets.",
                }
            )
            return _format_set(result), steps

        if op == "intersection":
            result = a_set & b_set
            steps.append(
                {
                    "step": 2,
                    "operation": "Keep only common elements",
                    "expression": f"{a_name} intersection {b_name} = {_format_set(result)}",
                    "explanation": "The intersection contains only the elements present in both sets.",
                }
            )
            return _format_set(result), steps

        if op == "difference":
            result = a_set - b_set
            steps.append(
                {
                    "step": 2,
                    "operation": f"Remove the elements of {b_name} from {a_name}",
                    "expression": f"{a_name} - {b_name} = {_format_set(result)}",
                    "explanation": "Set difference keeps the elements of the first set that are not in the second set.",
                }
            )
            return _format_set(result), steps

        is_subset = a_set <= b_set
        relation = "Yes" if is_subset else "No"
        steps.append(
            {
                "step": 2,
                "operation": "Compare elements of the two sets",
                "expression": f"Every element of {a_name} is{' ' if is_subset else ' not '}in {b_name}",
                "explanation": "A set is a subset if each of its elements appears in the other set.",
            }
        )
        return relation, steps

    if op == "complement":
        a_name = groups[0]
        if "U" not in named_sets or a_name not in named_sets:
            return None
        universe = named_sets["U"]
        target_set = named_sets[a_name]
        result = universe - target_set
        steps.extend(
            [
                {
                    "step": 1,
                    "operation": "Identify the universal set and the given set",
                    "expression": f"U = {_format_set(universe)}, {a_name} = {_format_set(target_set)}",
                    "explanation": "Complement is always taken relative to the universal set.",
                },
                {
                    "step": 2,
                    "operation": f"Remove the elements of {a_name} from U",
                    "expression": f"{a_name}' = {_format_set(result)}",
                    "explanation": "The complement contains all elements of the universal set that are not in the given set.",
                },
            ]
        )
        return _format_set(result), steps

    return None


def _solve_cardinality(question: str) -> tuple[str, list[dict]] | None:
    target = _extract_target_expression(question)
    if not target or target[0] not in {"card_union", "card_intersection"}:
        return None

    _, groups = target
    a_name, b_name = groups
    singles = _extract_single_cardinalities(question)
    pairs = _extract_pair_cardinalities(question)
    key = tuple(sorted((a_name, b_name)))
    union_key = (key[0], "union", key[1])
    inter_key = (key[0], "intersection", key[1])

    steps = [
        {
            "step": 1,
            "operation": "Write the known cardinalities",
            "expression": ", ".join(
                part
                for part in [
                    f"n({a_name}) = {singles[a_name]}" if a_name in singles else "",
                    f"n({b_name}) = {singles[b_name]}" if b_name in singles else "",
                    f"n({a_name} intersection {b_name}) = {pairs[inter_key]}" if inter_key in pairs else "",
                    f"n({a_name} union {b_name}) = {pairs[union_key]}" if union_key in pairs else "",
                ]
                if part
            ),
            "explanation": "Collect the values given in the question before applying a cardinality formula.",
        }
    ]

    if target[0] == "card_union":
        if a_name in singles and b_name in singles and inter_key in pairs:
            value = singles[a_name] + singles[b_name] - pairs[inter_key]
            steps.append(
                {
                    "step": 2,
                    "operation": "Apply inclusion-exclusion",
                    "expression": f"n({a_name} union {b_name}) = {singles[a_name]} + {singles[b_name]} - {pairs[inter_key]} = {value}",
                    "explanation": "Subtract the common elements once because they are counted twice in n(A) + n(B).",
                }
            )
            return str(value), steps

    if target[0] == "card_intersection":
        if a_name in singles and b_name in singles and union_key in pairs:
            value = singles[a_name] + singles[b_name] - pairs[union_key]
            steps.append(
                {
                    "step": 2,
                    "operation": "Rearrange the inclusion-exclusion formula",
                    "expression": f"n({a_name} intersection {b_name}) = {singles[a_name]} + {singles[b_name]} - {pairs[union_key]} = {value}",
                    "explanation": "Rearrange n(A union B) = n(A) + n(B) - n(A intersection B) to get the intersection.",
                }
            )
            return str(value), steps

    return None


def solve_sets(question: str) -> tuple[str, list[dict]]:
    try:
        normalized = _normalize_question(question)
        explicit_result = _solve_explicit_set_operation(normalized)
        if explicit_result:
            return explicit_result

        cardinality_result = _solve_cardinality(normalized)
        if cardinality_result:
            return cardinality_result

        return "Error solving sets: unsupported set question format.", []

    except Exception as e:
        return f"Error solving sets: {e}", []
