"""
Lightweight attacker-progression model. Represents common ATT&CK kill-chain
transitions as a weighted directed graph, so Strategist can answer "given the
techniques observed so far, what's the attacker likely to do next?"

Foundation scope: a small, hand-authored transition graph covering common
intrusion patterns (initial access -> execution -> credential access ->
lateral movement -> impact). This is exactly the kind of thing that should
eventually be learned from historical incident data — the graph structure
here is the seam where that upgrade plugs in.
"""
from __future__ import annotations

import networkx as nx

# (from_technique, to_technique, weight) — weight = rough empirical likelihood
_TRANSITIONS = [
    ("T1078", "T1059.001", 0.6),          # Valid Accounts -> PowerShell execution
    ("T1059.001", "T1003.001", 0.5),      # PowerShell -> LSASS credential dumping
    ("T1003.001", "T1021.001", 0.55),     # Credential dumping -> RDP lateral movement
    ("T1021.001", "T1486", 0.4),          # Lateral movement -> Data encrypted for impact (ransomware)
    ("T1078", "T1021.001", 0.35),         # Valid Accounts -> direct lateral movement
]


def _build_graph() -> nx.DiGraph:
    g = nx.DiGraph()
    for src, dst, weight in _TRANSITIONS:
        g.add_edge(src, dst, weight=weight)
    return g


_kill_chain_graph = _build_graph()


def predict_next_techniques(observed_technique_ids: list[str], top_n: int = 3) -> list[dict]:
    """Given technique(s) already observed, rank plausible next techniques by
    weighted out-degree across all observed nodes present in the model."""
    scores: dict[str, float] = {}
    for tid in observed_technique_ids:
        if tid not in _kill_chain_graph:
            continue
        for _, target, data in _kill_chain_graph.out_edges(tid, data=True):
            scores[target] = max(scores.get(target, 0.0), data["weight"])

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    return [{"technique_id": tid, "likelihood": round(score, 2)} for tid, score in ranked]
