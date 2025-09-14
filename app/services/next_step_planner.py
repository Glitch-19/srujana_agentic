import sympy as sp
from typing import Optional, Dict, List, Any
from collections import Counter


def _implicit_mul(text: str) -> str:
    import re
    return re.sub(r"(\d)([a-zA-Z])", r"\1*\2", text)

def _safe_parse(expr: str):
    if expr is None:
        return None
    expr = _implicit_mul(expr)
    if expr.count('=') == 1 and '==' not in expr:
        lhs, rhs = expr.split('=')
        try:
            return sp.Eq(sp.sympify(lhs), sp.sympify(rhs))
        except Exception:
            return None
    try:
        return sp.sympify(expr)
    except Exception:
        return None


CURATED_FALLBACKS = {
    "distribution": "Expand the parentheses by multiplying each inner term by the factor outside.",
    "combine_like_terms": "Group terms with identical variable parts and add/subtract their coefficients.",
}


def _token_multiset(expr: sp.Expr) -> Counter:
    # Rough tokenization into symbol names and integer constants
    tokens: List[str] = []
    for atom in expr.atoms(sp.Symbol):
        tokens.append(str(atom))
    for num in expr.atoms(sp.Integer):
        tokens.append(str(num))
    return Counter(tokens)


def _detect_extraneous(before: Optional[sp.Expr], after: sp.Expr) -> List[str]:
    if before is None:
        return []
    b = _token_multiset(before)
    a = _token_multiset(after)
    extras = []
    for tok, cnt in a.items():
        if cnt > b.get(tok, 0):
            extras.append(tok)
    return extras


def _structure_entropy(expr: sp.Expr) -> float:
    try:
        # Use token multiset distribution entropy as complexity proxy
        multiset = _token_multiset(expr)
        total = sum(multiset.values()) or 1
        import math
        return -sum((c/total) * math.log2(c/total) for c in multiset.values())
    except Exception:
        return 0.0


def suggest_next_step(problem: str, user_step: str, previous_step: Optional[str] = None) -> Dict:
    """Enhanced multi-step planner.
    Adds:
      - 2-step plan preview where possible
      - Heuristic confidence score (0-1)
      - Layered explanations: short, detailed
      - Extraneous token detection (introducing new symbols unexpectedly)
      - Curated fallback hint if symbolic expansion yields no change but pattern implied.
    """
    parsed_problem = _safe_parse(problem)
    parsed_user = _safe_parse(user_step)
    parsed_prev = _safe_parse(previous_step) if previous_step else None
    if parsed_user is None:
        return {"status": "unparseable", "suggested": None, "rationale": "Expression could not be parsed—check syntax first (parentheses, operators).", "confidence": 0.1, "plan": [], "explanations": {"short": "Fix syntax", "detailed": "The expression could not be parsed. Check for missing operators or unmatched parentheses."}, "extraneous_tokens": [], "paths": [], "undo_suggestion": None}

    # Undo suggestion if extraneous tokens relative to previous step
    undo_suggestion = None
    if parsed_prev is not None:
        extraneous_vs_prev = _detect_extraneous(parsed_prev, parsed_user)
        if extraneous_vs_prev:
            undo_suggestion = previous_step

    # Handle equation solving guidance (quadratic focus): if expression is Eq
    if isinstance(parsed_user, sp.Equality):
        lhs = parsed_user.lhs - parsed_user.rhs
        poly = sp.expand(lhs)
        degree = sp.Poly(poly).degree() if poly.is_polynomial() else None
        if degree == 2:
            factored = sp.factor(poly)
            if factored != poly:
                plan = [
                    {"action": "move_all_to_lhs", "result": str(poly)},
                    {"action": "factor_quadratic", "result": str(factored)},
                    {"action": "apply_zero_product", "result": "set each factor = 0"},
                ]
                roots = sp.solve(sp.Eq(poly, 0))
                plan.append({"action": "solutions", "result": ", ".join(str(r) for r in roots)})
                return {
                    "status": "quadratic_factor",
                    "suggested": str(factored),
                    "rationale": "Factor the quadratic and use the zero-product property to solve.",
                    "confidence": 0.9,
                    "plan": plan,
                    "explanations": {
                        "short": "Factor then solve.",
                        "detailed": "Bring all terms to one side, factor the quadratic expression, set each factor equal to zero, and solve for the variable."
                    },
                    "extraneous_tokens": [],
                    "paths": [plan],
                    "undo_suggestion": undo_suggestion,
                }

    # 1. Check for parentheses suitable for distribution
    if '(' in user_step and ')' in user_step:
        expanded = sp.expand(parsed_user)
        if str(expanded) != user_step:
            # Second step preview: simplify expanded form
            second = sp.simplify(expanded)
            plan = [
                {"action": "distribute", "result": str(expanded)},
                {"action": "simplify_like_terms", "result": str(second)} if str(second) != str(expanded) else None,
            ]
            plan = [p for p in plan if p]
            extraneous = _detect_extraneous(parsed_user, expanded)
            confidence = 0.9 - 0.05 * _structure_entropy(parsed_user)
            return {
                "status": "distribution",
                "suggested": str(expanded),
                "rationale": "Distribute coefficients across parentheses to remove grouping.",
                "confidence": max(0.1, min(1.0, confidence)),
                "plan": plan,
                "explanations": {
                    "short": "Distribute to remove parentheses.",
                    "detailed": "Multiply each term inside the parentheses by the factor outside to eliminate the grouping; then consider combining like terms if any remain."
                },
                "extraneous_tokens": extraneous,
                "paths": [plan],
                "undo_suggestion": undo_suggestion,
            }

    # 2. Combine like terms
    simplified = sp.simplify(parsed_user)
    if str(simplified) != user_step:
        extraneous = _detect_extraneous(parsed_user, simplified)
        confidence = 0.75 - 0.05 * _structure_entropy(parsed_user)
        # Alternate path exploration: attempt factor then expand again (toy branching)
        alt_paths: List[List[Dict[str, str]]] = []
        try:
            factored = sp.factor(parsed_user)
            if str(factored) != user_step and str(factored) != str(simplified):
                alt_paths.append([
                    {"action": "factor", "result": str(factored)},
                    {"action": "expand", "result": str(sp.expand(factored))}
                ])
        except Exception:
            pass
        return {
            "status": "combine_like_terms",
            "suggested": str(simplified),
            "rationale": "Combine like terms to reach a simpler canonical form.",
            "confidence": max(0.1, min(1.0, confidence)),
            "plan": [{"action": "simplify_like_terms", "result": str(simplified)}],
            "explanations": {
                "short": "Combine like terms.",
                "detailed": "Identify terms that share identical variable parts and add/subtract their coefficients to reduce expression length."
            },
            "extraneous_tokens": extraneous,
            "paths": [[{"action": "simplify_like_terms", "result": str(simplified)}]] + alt_paths,
            "undo_suggestion": undo_suggestion,
        }

    # 3. Already simplest relative to problem
    if parsed_problem is not None:
        target_simplified = sp.simplify(parsed_problem)
        if sp.simplify(parsed_user - target_simplified) == 0:
            return {"status": "complete", "suggested": None, "rationale": "Expression appears fully simplified.", "confidence": 0.95, "plan": [], "explanations": {"short": "Done.", "detailed": "The expression matches the fully simplified target form."}, "extraneous_tokens": [], "paths": [], "undo_suggestion": undo_suggestion}

    # Curated fallback if we expected distribution or combination but nothing changed
    fallback_hint = None
    if '(' in problem and '(' in user_step:
        fallback_hint = CURATED_FALLBACKS.get('distribution')
    result = {
        "status": "no_change",
        "suggested": None,
        "rationale": "No obvious next algebraic simplification—proceed to next phase.",
        "confidence": 0.4,
        "plan": [],
        "explanations": {
            "short": "No direct simplification.",
            "detailed": "The system did not detect a high-confidence algebraic transformation. Review earlier steps or verify the target form."
        },
        "extraneous_tokens": [],
        "paths": [],
        "undo_suggestion": undo_suggestion,
    }
    if fallback_hint:
        result["fallback_hint"] = fallback_hint
    return result
