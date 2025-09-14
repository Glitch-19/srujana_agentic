from typing import List, Dict, Any
import sympy as sp
from .diff_utils import diff_tokens

_PARSE_HINT = (
    "If you intended multiplication, write 3*x not 3x; use '=' only for equations like x^2-5*x+6=0."
)


def parse_expression(expr: str):
    if expr is None:
        return None
    # Normalize implicit multiplication: insert * between number+symbol (e.g., 3x -> 3*x)
    import re
    norm = re.sub(r"(\d)([a-zA-Z])", r"\1*\2", expr)
    # Support single '=' by turning into Eq(lhs,rhs) for comparison / simplification attempts
    if norm.count('=') == 1 and '==' not in norm:
        lhs, rhs = norm.split('=')
        try:
            return sp.Eq(sp.sympify(lhs), sp.sympify(rhs))
        except Exception:
            return None
    try:
        return sp.sympify(norm)
    except Exception:
        return None


def analyze_steps(problem: str, steps: List[str]) -> Dict[str, Any]:
    # Problem final simplified form
    target = parse_expression(problem)
    analysis = []
    prev = None
    prev_raw = None
    
    def canonical(expr):
        """Convert expression or Eq into a comparable canonical sympy expression."""
        if expr is None:
            return None
        try:
            if isinstance(expr, sp.Equality):
                return sp.simplify(expr.lhs - expr.rhs)
            return expr
        except Exception:
            return expr
    for i, step in enumerate(steps):
        expr = parse_expression(step)
        status = "ok"
        issues = []
        if expr is None:
            status = "invalid"
            issues.append("Unparseable expression")
            issues.append(_PARSE_HINT)
        diff = None
        if prev_raw is not None:
            diff = diff_tokens(prev_raw, step)
        if prev is not None and expr is not None:
            # Use canonical forms to compare (handles Eq objects)
            try:
                c_curr = canonical(expr)
                c_prev = canonical(prev)
                if c_curr is not None and c_prev is not None and sp.simplify(c_curr - c_prev) == 0:
                    issues.append("No progress from previous step")
            except Exception:
                # Ignore comparison failures
                pass
        prev = expr if expr is not None else prev
        prev_raw = step
        analysis.append({
            "step_index": i,
            "raw": step,
            "status": status,
            "issues": issues,
            "diff": diff,
        })
    # Final correctness
    final_correct = False
    if prev is not None and target is not None:
        try:
            c_prev = canonical(prev)
            c_target = canonical(target)
            if c_prev is not None and c_target is not None:
                final_correct = sp.simplify(c_prev - c_target) == 0
        except Exception:
            final_correct = False
    return {"steps": analysis, "final_correct": final_correct}
