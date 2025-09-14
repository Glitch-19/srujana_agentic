from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import sympy as sp
from app.services.step_analyzer import analyze_steps
from app.services.feedback_engine import generate_feedback
from app.services.concept_graph import get_concept_subgraph
from app.agents import learning_agent
from app.services.storage import create_session, append_step, fetch_session, update_mastery, ensure_gamification_row, update_gamification
import uuid
import os, pathlib

app = FastAPI(title="Concept Gap Mapper AI Platform", version="0.1")

class StepRequest(BaseModel):
    problem: str
    steps: List[str]

class FeedbackRequest(BaseModel):
    problem: str
    user_step: str
    correct_step: Optional[str] = None
    context_concepts: Optional[List[str]] = None

class AgentLearnRequest(BaseModel):
    problem: str
    steps: List[str]

class StartSessionRequest(BaseModel):
    problem: str

class AddStepRequest(BaseModel):
    step: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/analyze_steps")
def analyze(req: StepRequest):
    return analyze_steps(req.problem, req.steps)

@app.post("/feedback")
def feedback(req: FeedbackRequest):
    # Attempt to infer a previous step if the user provided a list via correct_step (not typical) - keep simple here
    return generate_feedback(req.problem, req.user_step, req.correct_step, req.context_concepts or [], previous_step=None)

@app.get("/concepts/{topic}")
def concepts(topic: str):
    return get_concept_subgraph(topic)

@app.post("/agent/learn")
def agent_learn(req: AgentLearnRequest):
    return learning_agent(req.problem, req.steps)

@app.post("/session/start")
def start_session(req: StartSessionRequest):
    sid = str(uuid.uuid4())
    create_session(sid, req.problem)
    ensure_gamification_row(sid)
    return {"session_id": sid, "problem": req.problem}

@app.post("/session/{session_id}/step")
def add_step(session_id: str, req: AddStepRequest):
    try:
        sess = fetch_session(session_id)
        if not sess:
            raise HTTPException(status_code=404, detail="Session not found")
        append_step(session_id, req.step)
        sess = fetch_session(session_id)
        analysis = analyze_steps(sess["problem"], sess["steps"])
        previous_step = sess["steps"][-2] if len(sess["steps"]) >= 2 else None
        fb = generate_feedback(sess["problem"], req.step, None, [], previous_step=previous_step)
        pattern = fb.get("pattern_code")
        if pattern and fb.get("suggested_concept_review"):
            update_mastery(session_id, fb["suggested_concept_review"], -0.2)
        else:
            if analysis.get("final_correct"):
                for concept in ["distribution", "combining_like_terms", "expression_simplification"]:
                    update_mastery(session_id, concept, 0.15)
        step_index = len(sess["steps"]) - 1
        update_gamification(session_id, analysis.get("final_correct"), step_index, recovered=False)
        sess = fetch_session(session_id)
        return {"session": sess, "analysis": analysis, "feedback": fb}
    except HTTPException:
        raise
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e), "detail": "Internal server error processing step", "step": req.step})

@app.get("/session/{session_id}")
def get_session(session_id: str):
    sess = fetch_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    return sess

static_dir = pathlib.Path(__file__).parent / 'static'
if static_dir.exists():
    app.mount('/demo', StaticFiles(directory=str(static_dir), html=True), name='demo')

@app.get('/demo', response_class=HTMLResponse)
async def demo_index(request: Request):
    index_path = static_dir / 'index.html'
    if index_path.exists():
        return index_path.read_text(encoding='utf-8')
    raise HTTPException(status_code=404, detail='Demo index not found')

# Redirect root -> /demo for convenience
@app.get('/', include_in_schema=False)
async def root_redirect():
    return RedirectResponse('/demo')

# Lightweight favicon to silence 404 in browser console
@app.get('/favicon.ico', include_in_schema=False)
async def favicon():
    svg = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>\n<rect width='64' height='64' rx='10' fill='#6366f1'/>\n<text x='50%' y='55%' font-size='34' text-anchor='middle' fill='white' font-family='Arial, sans-serif'>Σ</text>\n</svg>"""
    return Response(content=svg, media_type='image/svg+xml')

print('[[BOOT]] FastAPI starting. Static directory resolved to:', static_dir)

@app.get('/debug/info')
async def debug_info():
    return {
        'static_dir_exists': static_dir.exists(),
        'static_dir': str(static_dir),
        'mounted_paths': ['/demo'],
        'message': 'If static_dir_exists is false, the demo will 404.'
    }

# For local dev run: uvicorn app.main:app --reload
