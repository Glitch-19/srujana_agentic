from typing import List, Optional, Dict
from .next_step_planner import suggest_next_step

MOTIVATION_FRAGMENTS = [
    "You're very close—just a tiny adjustment!",
    "Great persistence! Let's refine one part.",
    "Nice effort—one small concept to revisit." ,
]

COMMON_PATTERN_HINTS = {
    "distribution_error": "Re-check distribution: a(b+c) should become ab+ac.",
    "combining_like_terms_error": "Look at like terms; combine coefficients of the same variable.",
    "sign_error": "Revisit sign handling: distributing a negative flips signs inside parentheses.",
    "redundant_parentheses": "You can remove parentheses around a single term or already simplified sum.",
    "unlike_terms_combined": "It looks like unlike terms were combined; only like-variable terms can merge.",
}


def detect_pattern(problem: str, user_step: str) -> Optional[str]:
    # Lightweight heuristic patterns
    if "+" in problem and "(" in problem and ")" in problem:
        # If user failed to expand parentheses fully
        if "(" in user_step:
            return "distribution_error"
    # Like terms pattern
    # (Simplified—extend with sympy diff in future)
    if user_step.count("x") > 2 and "+" in user_step and any(tok.strip()=="x" for tok in user_step.split("+")):
        return "combining_like_terms_error"
    if "--" in user_step or "+-" in user_step:
        return "sign_error"
    if user_step.startswith("(") and user_step.endswith(")") and user_step.count("(") == 1:
        return "redundant_parentheses"
    if any(part.strip()=="x" for part in user_step.split("+")) and any(part.strip().isdigit() for part in user_step.split("+")) and "x+3x" in user_step:
        return "unlike_terms_combined"
    return None


def generate_feedback(problem: str, user_step: str, correct_step: Optional[str], context_concepts: List[str], previous_step: Optional[str] = None) -> Dict:
    pattern = detect_pattern(problem, user_step)
    motivational = MOTIVATION_FRAGMENTS[hash(user_step) % len(MOTIVATION_FRAGMENTS)]
    hint = COMMON_PATTERN_HINTS.get(pattern, "Let's examine the transformation you attempted.")
    next_concept = None
    if pattern:
        # Map pattern to concept identifiers
        mapping = {
            "distribution_error": "distribution",
            "combining_like_terms_error": "combining_like_terms",
            "sign_error": "integer_operations",
            "redundant_parentheses": "expression_simplification",
            "unlike_terms_combined": "like_terms_rules",
        }
        next_concept = mapping.get(pattern)
    # Pass previous_step for undo / extraneous detection enhancements
    next_step = suggest_next_step(problem, user_step, previous_step=previous_step)
    extraneous_flag = bool(next_step.get('extraneous_tokens'))
    if extraneous_flag and not pattern:
        pattern = pattern or 'extraneous_tokens'
        hint = hint + " You introduced new symbols: " + ", ".join(next_step.get('extraneous_tokens')) if next_step.get('extraneous_tokens') else hint
    return {
        "motivational": motivational,
        "hint": hint,
        "suggested_concept_review": next_concept,
        "echo_user_step": user_step,
        "pattern_code": pattern,
        "next_step": next_step,
        "extraneous": extraneous_flag,
    }
