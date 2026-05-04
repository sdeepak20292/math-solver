from __future__ import annotations

import re

def extract_steps_and_details(explanation: str) -> tuple[list[dict], list[dict]]:
    """
    Extract both concise steps and detailed explanations.
    Returns: (steps, detailed_steps)
    Both lists will have the same length and corresponding indices.
    """
    if not explanation:
        return [], []

    lines = str(explanation).splitlines()
    steps: list[dict] = []
    detailed_steps: list[dict] = []
    
    # Patterns to match step headers
    step_patterns = [
        re.compile(r"^\*{0,2}\s*step\s*(\d+)\s*[:\.\)\-]\s*(.+?)\*{0,2}$", re.IGNORECASE),
        re.compile(r"^(\d+)[\.\)]\s+(.+)$"),
        re.compile(r"^#{1,6}\s*step\s*(\d+)\s*[:\.\)\-]?\s*(.*)$", re.IGNORECASE),
    ]
    
    current_step = None
    current_content = []
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        
        # Check if this line is a step header
        is_step_header = False
        for pattern in step_patterns:
            match = pattern.match(stripped)
            if match:
                # Save previous step if exists
                if current_step is not None:
                    _finalize_both_steps(steps, detailed_steps, current_step, current_content)
                
                # Start new step
                step_num = int(match.group(1))
                step_title = match.group(2).strip()
                current_step = step_num
                current_content = [step_title] if step_title else []
                is_step_header = True
                break
        
        if not is_step_header and current_step is not None:
            if stripped not in ['**', '*', '---', '===']:
                current_content.append(stripped)
    
    # Finalize last step
    if current_step is not None:
        _finalize_both_steps(steps, detailed_steps, current_step, current_content)
    
    # If no steps found, use fallback
    if not steps:
        steps, detailed_steps = _fallback_both_steps(explanation)
    
    # Ensure both lists have the same length
    assert len(steps) == len(detailed_steps), "Steps and detailed steps must have same length"
    
    return steps, detailed_steps


def _finalize_both_steps(steps: list[dict], detailed_steps: list[dict], 
                         step_num: int, content: list[str]):
    """Create both concise and detailed step from the same content."""
    if not content:
        return
    
    full_text = "\n".join(content)
    
    # Extract the operation (first line, cleaned up)
    operation = content[0].rstrip('.').strip()
    
    # Extract mathematical expressions
    expression = _extract_primary_expression(full_text)
    
    # Create CONCISE explanation for main steps
    concise_explanation = _create_concise_explanation(operation, full_text, expression)
    
    # Create DETAILED explanation (cleaned but preserving detail)
    detailed_explanation = _create_detailed_explanation(full_text)
    
    # Add concise step
    steps.append({
        "step": step_num,
        "operation": operation,
        "expression": expression,
        "explanation": concise_explanation,
    })
    
    # Add detailed step
    detailed_steps.append({
        "step": step_num,
        "operation": operation,
        "expression": expression,
        "detailed_explanation": detailed_explanation,
        "key_points": _extract_key_points(full_text),
    })


def _create_detailed_explanation(text: str) -> str:
    """
    Clean and format the detailed explanation.
    Preserves important details but removes fluff.
    """
    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    cleaned_sentences = []
    seen = set()
    
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        
        # Skip duplicate sentences
        sent_lower = sent.lower()
        if sent_lower in seen:
            continue
        seen.add(sent_lower)
        
        # Skip filler phrases
        if any(filler in sent_lower for filler in [
            "and that's it",
            "remember,",
            "it's essential to",
            "don't forget",
        ]):
            continue
        
        # Clean up the sentence
        sent = sent.rstrip('.')
        
        # Add period if it doesn't end with punctuation
        if not sent[-1] in '.!?':
            sent += '.'
        
        cleaned_sentences.append(sent)
    
    # Join sentences into paragraphs for readability
    result = " ".join(cleaned_sentences)
    
    # Format equations on new lines for clarity
    result = _format_equations_in_text(result)
    
    return result


def _format_equations_in_text(text: str) -> str:
    """
    Format equations to appear on separate lines for better readability.
    Example: "We get 2x = 4" becomes "We get:\n2x = 4"
    """
    # Pattern to find equations
    equation_pattern = re.compile(r'([^.!?]*?)(\b(?:is|becomes|get|gives?|equals?)[:\s]+)([^.!?]*?=\s*[^.!?]+?)([.!?]|$)')
    
    def replace_equation(match):
        prefix = match.group(1).strip()
        connector = match.group(2).strip()
        equation = match.group(3).strip()
        end = match.group(4)
        
        if prefix:
            return f"{prefix} {connector}\n{equation}{end}"
        else:
            return f"{connector}\n{equation}{end}"
    
    return equation_pattern.sub(replace_equation, text)


def _extract_key_points(text: str) -> list[str]:
    """
    Extract key learning points from the detailed explanation.
    Useful for highlighting important concepts.
    """
    key_points = []
    
    # Look for sentences with key mathematical concepts
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    for sent in sentences:
        sent = sent.strip()
        
        # Check if sentence contains important teaching points
        if any(keyword in sent.lower() for keyword in [
            'to isolate',
            'to solve for',
            'keep the equation balanced',
            'same operation on both sides',
            'inverse operation',
            'cancel out',
            'simplify',
            'substitute',
        ]):
            key_points.append(sent.rstrip('.'))
    
    return key_points[:3]  # Limit to top 3 key points


def _extract_primary_expression(text: str) -> str:
    """Extract the main mathematical expression/result from the text."""
    lines = text.split('\n')
    expressions = []
    
    for line in lines:
        stripped = line.strip()
        
        # Skip lines that are clearly prose
        if any(word in stripped.lower() for word in [
            'we have', 'we can', 'we need', 'this will', 
            'remember', "let's", 'if we', 'our goal'
        ]):
            continue
        
        # Look for equations
        if '=' in stripped:
            expr = stripped.rstrip('.').strip()
            expr = re.sub(r'^[-•*]\s*', '', expr)
            
            if len(expr.split()) <= 10:
                expressions.append(expr)
    
    if expressions:
        # Prefer simplified results
        for expr in reversed(expressions):
            if re.match(r'^[a-z]\s*=\s*-?\d+\.?\d*$', expr, re.IGNORECASE):
                return expr
        
        # Return last 2 expressions if they show progression
        if len(expressions) > 1:
            return "\n".join(expressions[-2:])
        return expressions[-1]
    
    return ""


def _create_concise_explanation(operation: str, full_text: str, expression: str) -> str:
    """Create a short, teacher-style explanation (1-2 sentences max)."""
    sentences = re.split(r'(?<=[.!?])\s+', full_text)
    
    relevant = []
    for sent in sentences:
        sent = sent.strip()
        if not sent or sent.lower() == operation.lower():
            continue
        
        if len(sent.split()) > 25:
            continue
        
        if any(word in sent.lower() for word in [
            'subtract', 'add', 'multiply', 'divide', 
            'simplify', 'isolate', 'solve', 'get rid of'
        ]):
            relevant.append(sent.rstrip('.') + '.')
            break
    
    if relevant:
        return relevant[0]
    
    return operation + "."


def _fallback_both_steps(explanation: str) -> tuple[list[dict], list[dict]]:
    """Fallback when no explicit steps found."""
    paragraphs = [p.strip() for p in explanation.split("\n\n") if p.strip()]
    steps = []
    detailed_steps = []
    
    for idx, para in enumerate(paragraphs, start=1):
        if len(para) < 20:
            continue
        
        sentences = re.split(r'(?<=[.!?])\s+', para)
        operation = sentences[0].rstrip('.').strip() if sentences else para[:50]
        
        expression = _extract_primary_expression(para)
        concise = _create_concise_explanation(operation, para, expression)
        detailed = _create_detailed_explanation(para)
        
        steps.append({
            "step": len(steps) + 1,
            "operation": operation,
            "expression": expression or operation,
            "explanation": concise,
        })
        
        detailed_steps.append({
            "step": len(detailed_steps) + 1,
            "operation": operation,
            "expression": expression or operation,
            "detailed_explanation": detailed,
            "key_points": _extract_key_points(para),
        })
        
        if len(steps) >= 6:
            break
    
    return steps, detailed_steps


# Helper function to use in your existing code
def get_steps_from_response(explanation: str) -> dict:
    """
    Main function to extract steps from LLM response.
    Returns both concise and detailed steps.
    """
    steps, detailed_steps = extract_steps_and_details(explanation)
    
    # Ensure explanations
    steps = _ensure_step_explanations(steps)
    
    return {
        "steps": steps,
        "detailed_steps": detailed_steps,
    }


def _ensure_step_explanations(steps: list[dict]) -> list[dict]:
    """Guarantee each step has proper fields and concise content."""
    normalized = []
    
    for idx, s in enumerate(steps, start=1):
        step_no = s.get("step", idx)
        operation = str(s.get("operation", "")).strip()
        expression = str(s.get("expression", "")).strip()
        explanation = str(s.get("explanation", "")).strip()
        
        if expression == operation:
            expression = operation.split('.')[0]
        
        if explanation:
            sentences = re.split(r'(?<=[.!?])\s+', explanation)
            if len(sentences) > 2:
                explanation = ". ".join(sentences[:2]) + "."
        
        normalized.append({
            "step": step_no,
            "operation": operation,
            "expression": expression,
            "explanation": explanation,
        })
    
    return normalized