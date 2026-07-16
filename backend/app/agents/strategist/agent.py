"""
Strategist — Intent Prediction & Attack Graph Construction
--------------------------------------------------------------
Responsibilities:
  1. Take Oracle's anomaly + Athena's MITRE mappings and synthesize a Threat:
     what likely happened, how confident we are, what evidence supports it.
  2. Predict the attacker's probable next step(s) using the kill-chain model
     (app/graph/attack_path.py).
  3. Persist/update the attack graph in Neo4j so the frontend's React Flow
     graph and timeline can render it.

Strategist is where "detection" becomes "narrative" — it is the last agent
before Commander turns that narrative into human language.
"""
from __future__ import annotations

from app.agents.core.base import AgentContext, AgentResult, BaseAgent
from app.graph.attack_path import predict_next_techniques
from app.graph.neo4j_client import neo4j_client


class StrategistAgent(BaseAgent):
    name = "strategist"

    async def process(self, context: AgentContext) -> AgentResult:
        anomaly_result = context.upstream.get("oracle")
        athena_result = context.upstream.get("athena")

        if not anomaly_result or not athena_result:
            return AgentResult(
                agent_name=self.name,
                success=False,
                error="Strategist requires both Oracle and Athena results upstream",
            )

        mitre_mappings = athena_result.data.get("mitre_mappings", [])
        observed_ids = [m["technique_id"] for m in mitre_mappings if m.get("technique_id")]
        predicted_next = predict_next_techniques(observed_ids)

        anomaly_score = anomaly_result.data.get("anomaly_score", 0.0)
        mitre_confidence = mitre_mappings[0]["match_confidence"] if mitre_mappings else 0.0
        # Composite confidence: anomaly strength blended with intel-match strength.
        confidence = round((anomaly_score * 0.6) + (mitre_confidence * 0.4), 3)
        risk_score = round(confidence * 100, 1)

        threat_id = context.correlation_id
        title = self._build_title(mitre_mappings)

        if mitre_mappings:
            await neo4j_client.upsert_threat_node(threat_id, title, self._severity_for(risk_score))
            for m in mitre_mappings:
                await neo4j_client.link_threat_to_technique(threat_id, m["technique_id"], "MAPPED_TO")
            for p in predicted_next:
                await neo4j_client.link_threat_to_technique(threat_id, p["technique_id"], "PREDICTED_NEXT")

        reasoning = (
            f"Correlated an anomaly (score {anomaly_score:.2f}) with "
            f"{len(mitre_mappings)} MITRE technique match(es). "
            f"Composite confidence {confidence:.0%} based on anomaly strength and "
            f"intel-match quality. Predicted {len(predicted_next)} likely next step(s) "
            f"from the kill-chain transition model."
        )

        return AgentResult(
            agent_name=self.name,
            success=True,
            data={
                "threat_id": threat_id,
                "title": title,
                "confidence": confidence,
                "risk_score": risk_score,
                "mitre_mappings": mitre_mappings,
                "predicted_next_steps": predicted_next,
            },
            reasoning=reasoning,
            confidence=confidence,
        )

    @staticmethod
    def _build_title(mitre_mappings: list[dict]) -> str:
        if not mitre_mappings:
            return "Unclassified anomalous behavior"
        top = mitre_mappings[0]
        return f"Suspected {top.get('name', 'technique')} activity"

    @staticmethod
    def _severity_for(risk_score: float) -> str:
        if risk_score >= 80:
            return "critical"
        if risk_score >= 60:
            return "high"
        if risk_score >= 35:
            return "medium"
        return "low"
