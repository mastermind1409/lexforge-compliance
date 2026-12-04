"""LangGraph Orchestrator coordinating all 6 specialist agents."""

from __future__ import annotations

from pathlib import Path

from langgraph.graph import END, StateGraph

from lexforge.agents.specialists import (
    conflict_agent,
    make_analysis_node,
    make_research_node,
    make_risk_node,
    make_verification_node,
    solutions_agent,
)
from lexforge.agents.state import LexForgeState
from lexforge.models.db import Database
from lexforge.models.domain import ProductProfile


def _route_after_verification(state: LexForgeState) -> str:
    if state.get("needs_retry"):
        return "analysis"
    return "conflict"


def build_lexforge_graph(db: Database, rules_path: Path):
    graph = StateGraph(LexForgeState)
    graph.add_node("research", make_research_node(db))
    graph.add_node("analysis", make_analysis_node(db))
    graph.add_node("verification", make_verification_node(db))
    graph.add_node("conflict", conflict_agent)
    graph.add_node("risk", make_risk_node(rules_path))
    graph.add_node("solutions", solutions_agent)

    graph.set_entry_point("research")
    graph.add_edge("research", "analysis")
    graph.add_edge("analysis", "verification")
    graph.add_conditional_edges(
        "verification",
        _route_after_verification,
        {"analysis": "analysis", "conflict": "conflict"},
    )
    graph.add_edge("conflict", "risk")
    graph.add_edge("risk", "solutions")
    graph.add_edge("solutions", END)

    return graph.compile()


def run_lexforge_pipeline(
    profile: ProductProfile,
    db: Database,
    rules_path: Path,
    demo_mode: bool = True,
    simulate_bad_quote_once: bool = False,
) -> LexForgeState:
    app = build_lexforge_graph(db, rules_path)
    initial_state: LexForgeState = {
        "profile": profile,
        "demo_mode": demo_mode,
        "simulate_bad_quote_once": simulate_bad_quote_once,
        "retry_count": 0,
        "human_review_queue": [],
        "trace_log": [],
    }
    return app.invoke(initial_state)
