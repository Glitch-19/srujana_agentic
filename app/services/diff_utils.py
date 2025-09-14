import re
from typing import List, Dict, Any

TOKEN_PATTERN = re.compile(r"[A-Za-z]+|\d+|[^\sA-Za-z\d]")


def tokenize(expr: str) -> List[str]:
    return TOKEN_PATTERN.findall(expr.replace(" ", ""))


def diff_tokens(prev: str, curr: str) -> Dict[str, Any]:
    """Return a lightweight token diff between two algebra step strings.

    Structure:
    {
      tokens_prev: [...],
      tokens_curr: [...],
      added: [...],
      removed: [...],
      operations: [ { op: 'equal'|'add'|'remove'|'replace', prev: [...], curr: [...] } ]
    }
    """
    import difflib

    prev_tokens = tokenize(prev) if prev is not None else []
    curr_tokens = tokenize(curr) if curr is not None else []

    sm = difflib.SequenceMatcher(a=prev_tokens, b=curr_tokens)
    added, removed, operations = [], [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        seg_prev = prev_tokens[i1:i2]
        seg_curr = curr_tokens[j1:j2]
        if tag == 'insert':
            added.extend(seg_curr)
            operations.append({"op": "add", "prev": [], "curr": seg_curr})
        elif tag == 'delete':
            removed.extend(seg_prev)
            operations.append({"op": "remove", "prev": seg_prev, "curr": []})
        elif tag == 'replace':
            removed.extend(seg_prev)
            added.extend(seg_curr)
            operations.append({"op": "replace", "prev": seg_prev, "curr": seg_curr})
        else:  # equal
            operations.append({"op": "equal", "prev": seg_prev, "curr": seg_curr})
    return {
        "tokens_prev": prev_tokens,
        "tokens_curr": curr_tokens,
        "added": added,
        "removed": removed,
        "operations": operations,
    }
