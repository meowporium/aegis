"""
Athena — Threat Intelligence RAG
-----------------------------------
Responsibilities:
  1. Given an anomaly's explanation/context, retrieve the most relevant
     MITRE ATT&CK techniques (and, as corpora grow, CVEs / NIST / CERT
     advisories) from Qdrant.
  2. Return grounded, cited matches — never an LLM's unsourced guess.

Athena is the only agent that touches the vector store; Strategist and
Commander consume her output rather than querying Qdrant themselves.
"""
from __future__ import annotations

from app.agents.core.base import AgentContext, AgentResult, BaseAgent
from app.rag.service import rag_service


class AthenaAgent(BaseAgent):
    name = "athena"

    async def process(self, context: AgentContext) -> AgentResult:
        query_text = context.payload.get("query_text")
        if not query_text:
            return AgentResult(agent_name=self.name, success=False, error="no query_text in payload")

        top_k = context.payload.get("top_k", 3)
        hits = rag_service.search(query_text, top_k=top_k, source_filter="mitre_attack")

        mappings = [
            {
                "technique_id": h.metadata.get("technique_id"),
                "name": h.metadata.get("name"),
                "tactic": h.metadata.get("tactic"),
                "match_confidence": round(h.score, 3),
                "rationale": h.text[:280],
            }
            for h in hits
        ]

        reasoning = (
            f"Searched the MITRE ATT&CK corpus for behavior matching: \"{query_text[:120]}\". "
            f"Found {len(mappings)} candidate technique(s), ranked by semantic similarity."
            if mappings
            else "No techniques in the corpus met the similarity bar for this behavior."
        )

        return AgentResult(
            agent_name=self.name,
            success=True,
            data={"mitre_mappings": mappings},
            reasoning=reasoning,
            confidence=mappings[0]["match_confidence"] if mappings else 0.0,
        )
