from typing import Dict, Any, List
from app.services.step_analyzer import analyze_steps
from app.services.feedback_engine import generate_feedback
from app.services.concept_graph import get_concept_subgraph

# Simple orchestrator for hackathon MVP

def learning_agent(problem: str, steps: List[str]) -> Dict[str, Any]:
    analysis = analyze_steps(problem, steps)
    last_step = steps[-1]
    fb = generate_feedback(problem, last_step, None, [])
    return {"analysis": analysis, "feedback": fb}
