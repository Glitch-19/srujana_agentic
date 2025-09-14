<div align="center">

# Concept Gap Mapper (Agentic AI Learning Platform)

Accelerated AI platform to detect, map, and repair student concept gaps in STEM problem solving using agentic AI, symbolic reasoning, and motivational feedback loops. Built for a 48‑hour hackathon: feasible core MVP, clearly extensible into a full adaptive learning ecosystem.

</div>

## 1. Problem & Vision
Traditional EdTech flags answers as right/wrong but fails to: (1) locate the precise conceptual gap, (2) intercept misconceptions mid‑solution, (3) sustain motivation. Our platform creates a dynamic Concept Gap Map (CGM) that traces each learner action to underlying concepts, generating real‑time formative guidance without discouragement.

## 2. Core Value Proposition
1. Real‑time micro‑step analysis (symbolic + LLM hybrid)
2. Concept graph–driven personalization (prereq traversal)
3. Motivational, non‑judgmental feedback (“You’re one transformation away…”) instead of hard failure
4. Agentic orchestration: reasoning agent + pedagogy agent + motivation agent + retrieval agent
5. Game layer (“Concept Streaks”, “Recovery Bonus”) for resilience

## 3. 48‑Hour MVP Scope (In Scope vs Later)
In Scope (MVP):
- Algebra simplification & linear equation steps (SymPy parsing)
- Lightweight concept graph (NetworkX)
- Step analyzer heuristics + symbolic equivalence
- Feedback engine with motivational templates
- Single agent orchestrator (expandable multi-agent pipeline)
- REST API (FastAPI) + minimal React (optional future) or Swagger UI demonstration
- Basic session memory (in‑memory dict)

Deferred (Post‑hackathon): multi‑modal handwriting OCR, spaced repetition scheduler, teacher dashboard, adaptive difficulty model, advanced RL tutor personalization, speech interface.

## 4. High-Level Architecture
```
 User UI  --->  API Gateway (FastAPI)  --->  Orchestrator Agent
															 |              /      |        \
															 |         Step Analyzer  Concept Graph
															 |                |             |
															 |           Feedback Engine    |
															 |                |             |
															 +---- Vector Store / Embeddings (hint retrieval)
																						|
																				 LLM (optional, guarded)
```
Components:
- Step Analyzer: parses each step, detects transformation correctness, progress, structural errors.
- Concept Graph Service: small directed graph of concept prerequisites; feeds targeted remediation.
- Feedback Engine: merges detection + concept state → motivational micro‑coaching.
- Orchestrator Agent: sequences (analyze → gap map update → feedback → next task suggestion).
- Retrieval Layer (future): dense embeddings for hint examples.

## 5. Data Model (MVP Simplified)
LearnerState:
```
{
	user_id: str,
	active_problem: str,
	steps: [ { raw: str, parsed_ok: bool, issues: [..], timestamp } ],
	concept_mastery: { concept_id: { evidence: float, last_seen: ts } },
	motivational_state: { streak: int, last_feedback_tone: str }
}
```

Concept Graph Node:
```
{ id: str, prereq: [ids], description: str, difficulty: int }
```

Feedback Object:
```
{
	motivational: str,
	hint: str,
	suggested_concept_review: str | null,
	echo_user_step: str
}
```

## 6. Algebra Scenario (Analytical Walkthrough)
Example problem: 3(x+4)+2x
Correct simplification path:
1. Distribute: 3x + 12 + 2x
2. Combine like terms: 5x + 12

Common Student Error Patterns:
- Partial distribution: 3x + 4 + 2x (missed multiplying 4)
- Over‑distribution: 3x + 12x + 2x (misapplied parentheses)
- Combining unlike: 3(x+4) + 2x → 5(x+4)

Detection Strategy (MVP):
1. Parse canonical target expression with SymPy.
2. For each step Sᵢ: parse to SymPy exprᵢ (if fail → syntax issue).
3. Check if exprᵢ is algebraically equivalent to some valid intermediate transformation set (precomputed minimal path states). If not, diff structural elements:
	 - Parentheses still present? Possibly missed distribution.
	 - Coefficient mismatch on constants vs variable terms? Suggest distribution or combining like terms.
4. If step is equivalent to previous: “No net progress” (gentle nudge).
5. If incorrect but close (Levenshtein on token list or term multiset overlap > threshold): Use encouraging template.

Motivational Template Logic (Pseudo):
```
if structural_close and not correct:
	msg = choose(["You're very close—tiny adjustment ahead!",
								"Great effort—one distribution check will fix this."])
elif syntax_error:
	msg = "Nice try—let's tune the format. Want a hint on parentheses?"
else:
	msg = "Solid persistence—let's focus on distributing first."
```

Gap Mapping:
- Pattern → Concept tag (e.g., distribution_error → 'distribution')
- Increment misconception counter; if > threshold, schedule micro‑lesson snippet.

## 7. Algorithms (MVP Detail)
Step Parsing:
```
sympy.sympify(step) -> Expr | None
```
Progress Check:
```
progress = not equivalent(exprᵢ, exprᵢ₋₁)
```
Concept Attribution (heuristic rules table):
```
if '(' in problem and '(' in user_step: distribution_error
if repeated variable tokens with '+' segments: combining_like_terms_error
```
Later: train classifier on (step_diff, AST features) → concept label.

## 8. API Endpoints (Current)
| Method | Path | Purpose |
|--------|------|---------|
| GET | /health | Liveness |
| POST | /analyze_steps | Batch analyze submitted steps |
| POST | /feedback | Generate feedback for one step |
| POST | /agent/learn | Orchestrated analysis+feedback |
| GET | /concepts/{topic} | Return concept subgraph |
| POST | /session/start | Begin a session (tracks mastery/gamification) |
| POST | /session/{id}/step | Append step -> returns analysis+feedback+next_step |
| GET | /session/{id} | Retrieve session state |

Sample Request:
```
POST /agent/learn
{
	"problem": "3(x+4)+2x",
	"steps": ["3(x+4)+2x", "3x+12+2x", "5x+12"]
}
```

## 9. Tech Stack Rationale
- FastAPI: rapid async API, automatic docs
- SymPy: deterministic algebra equivalence (lower cost than full LLM reasoning)
- NetworkX: fast concept graph prototyping
- Pydantic v2: data validation
- Optional LLM (later): only for natural language hint reframing (guardrail: teacher-approved templates)
- Vector Store (FAISS + sentence-transformers) for scalable hint retrieval post‑MVP

## 10. Game Layer (Future Extension)
- Streak Score: +1 for progress step; resets only on giving up
- Recovery Bonus: make a correction within 2 steps → bonus points
- Concept Badges: Achieve >0.8 mastery (evidence formula) across a concept’s prereqs

## 11. 48‑Hour Build Plan
Hour Blocks (Team of 3–4):
1–4: Requirements finalization, concept graph seed, repo scaffolding
5–10: Step analyzer + feedback heuristics
11–14: Agent orchestrator + API wiring
15–18: Basic session state & concept mastery counters
19–22: Swagger demo + sample frontend stub (React optional)
23–28: Add motivational template variety + edge cases
29–34: Embedding setup & retrieval placeholder (mock)
35–40: Load tests + polishing, logs, error taxonomy
41–44: Demo dataset & scripted walkthrough
45–48: Pitch deck + video + contingency buffer

## 12. Risk & Mitigation
- Parsing Failures: fallback to token-level heuristic; show neutral guidance
- Over‑generic Feedback: diversify template pools with pattern keys
- Time Creep: lock scope to algebra; geometry or word problems after hackathon
- LLM Latency: keep LLM optional; core logic symbolic

## 13. Local Development
Activate virtual environment (already present) or create new:
```
myenv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open docs at: http://127.0.0.1:8000/docs

### 13.1 Session Workflow (New)
1. POST /session/start with `{ "problem": "3(x+4)+2x" }` → returns `session_id`.
2. POST /session/{session_id}/step with `{ "step": "3(x+4)+2x" }` (initial copy allowed).
3. Continue sending transformed steps; each response returns: session (all steps), analysis, feedback.
4. GET /session/{session_id} to retrieve state.

### 13.2 Built-in Demo UI
After server start, open: http://127.0.0.1:8000/demo
Features: start session, submit steps, view motivational feedback & raw analysis JSON. Pure static HTML/JS (no build chain) for hackathon speed.

#### 13.2.1 Enhanced Visuals (Added)
 Next-step guidance: each feedback now includes `next_step` object: `{ status, suggested, rationale, confidence, plan:[{action,result}], explanations:{short,detailed}, extraneous_tokens:[], fallback_hint? }`
The demo page now also shows:

Front-end is intentionally framework-free for clarity and fast iteration.

#### If /demo does not load
Checklist:
1. Server started from project root (`uvicorn app.main:app --reload`)
2. File exists at `app/static/index.html`
3. Access exact URL (no uppercase) http://127.0.0.1:8000/demo
4. If 404 persists: try http://127.0.0.1:8000/demo/index.html
5. Ensure virtualenv installed dependencies: `pip show fastapi`
6. Windows path edge case: run from directory containing `app` folder so relative static path resolves.
7. Restart server after adding new static files (FastAPI doesn't always detect file creation for mounts).

## 14. Minimal Usage Walkthrough
```
curl -X POST http://127.0.0.1:8000/agent/learn -H "Content-Type: application/json" -d "{\"problem\":\"3(x+4)+2x\",\"steps\":[\"3(x+4)+2x\",\"3x+12+2x\",\"5x+12\"]}"
```

## 15. Extensibility Roadmap
Short Term (2–4 wks):
- Add adaptive difficulty scoring
- Add misstep replay visualization (diff highlighting)
- Add JWT auth + user persistence (Postgres)

Mid Term:
- Train lightweight transformer for concept classification
- Teacher dashboard & cohort analytics
- Knowledge tracing (Bayesian / Deep KT)

Long Term:
- Multimodal input (handwriting + speech)
- RL-based agent tuning for optimal hint timing
- Marketplace of community-created concept packs

## 16. Ethical & Pedagogical Considerations
- Always encourage; never shame (“Almost there…” vs “Wrong.”)
- Provide explainability: link hint to concept definition
- Data minimization: store only necessary learning signals
- Bias mitigation: review templates for inclusive language

## 17. License & Attribution
Hackathon prototype. Add license per sponsor rules.

## 18. Quick Pitch (For Judges)
Your tutoring AI knows not only THAT a student erred—but WHY, WHERE in the concept chain, and HOW to motivate a resilient recovery in seconds—scaling high-quality formative feedback beyond human limits.

---
Happy building! Extend responsibly and keep learners motivated.

