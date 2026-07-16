"""
AEGIS Detection Pipeline (LangGraph)
----------------------------------------
Wires the five active agents into a single graph:

    Sentinel -> Oracle --[anomalous?]--> Athena -> Strategist -> Commander
                       \\--[not anomalous]--> END

Each node calls exactly one agent's `.run()` and writes its AgentResult into
shared pipeline state under `upstream`, which is how downstream agents access
prior results (see agents/core/base.py — AgentContext.upstream). This keeps
the isolation contract: nodes only touch the graph state, never each other.
"""
from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.athena.agent import AthenaAgent
from app.agents.commander.agent import CommanderAgent
from app.agents.core.base import AgentContext, AgentResult
from app.agents.oracle.agent import OracleAgent
from app.agents.sentinel.agent import SentinelAgent
from app.agents.strategist.agent import StrategistAgent

_sentinel = SentinelAgent()
_oracle = OracleAgent()
_athena = AthenaAgent()
_strategist = StrategistAgent()
_commander = CommanderAgent()


class PipelineState(TypedDict):
    correlation_id: str
    raw_event: dict[str, Any]
    results: dict[str, AgentResult]
    is_anomalous: bool


async def _sentinel_node(state: PipelineState) -> PipelineState:
    ctx = AgentContext(correlation_id=state["correlation_id"], payload={"raw_event": state["raw_event"]})
    result = await _sentinel.run(ctx)
    state["results"]["sentinel"] = result
    return state


async def _oracle_node(state: PipelineState) -> PipelineState:
    normalized_event = state["results"]["sentinel"].data.get("normalized_event", {})
    ctx = AgentContext(correlation_id=state["correlation_id"], payload={"normalized_event": normalized_event})
    result = await _oracle.run(ctx)
    state["results"]["oracle"] = result
    state["is_anomalous"] = bool(result.data.get("is_anomalous"))
    return state


async def _athena_node(state: PipelineState) -> PipelineState:
    oracle_data = state["results"]["oracle"].data
    query_text = oracle_data.get("explanation", "")
    ctx = AgentContext(correlation_id=state["correlation_id"], payload={"query_text": query_text})
    result = await _athena.run(ctx)
    state["results"]["athena"] = result
    return state


async def _strategist_node(state: PipelineState) -> PipelineState:
    ctx = AgentContext(correlation_id=state["correlation_id"], upstream=state["results"])
    result = await _strategist.run(ctx)
    state["results"]["strategist"] = result
    return state


async def _commander_node(state: PipelineState) -> PipelineState:
    ctx = AgentContext(correlation_id=state["correlation_id"], upstream=state["results"])
    result = await _commander.run(ctx)
    state["results"]["commander"] = result
    return state


def _route_after_oracle(state: PipelineState) -> str:
    return "athena" if state["is_anomalous"] else "end"


def build_pipeline():
    graph = StateGraph(PipelineState)
    graph.add_node("sentinel", _sentinel_node)
    graph.add_node("oracle", _oracle_node)
    graph.add_node("athena", _athena_node)
    graph.add_node("strategist", _strategist_node)
    graph.add_node("commander", _commander_node)

    graph.set_entry_point("sentinel")
    graph.add_edge("sentinel", "oracle")
    graph.add_conditional_edges("oracle", _route_after_oracle, {"athena": "athena", "end": END})
    graph.add_edge("athena", "strategist")
    graph.add_edge("strategist", "commander")
    graph.add_edge("commander", END)

    return graph.compile()


detection_pipeline = build_pipeline()


async def run_pipeline_for_event(raw_event: dict, correlation_id: str) -> PipelineState:
    initial_state: PipelineState = {
        "correlation_id": correlation_id,
        "raw_event": raw_event,
        "results": {},
        "is_anomalous": False,
    }
    return await detection_pipeline.ainvoke(initial_state)
