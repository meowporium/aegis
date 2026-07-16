"""
Oracle — Behavioral Anomaly Detection & Threat Scoring
---------------------------------------------------------
Responsibilities:
  1. Maintain a rolling per-host / per-identity behavioral baseline
     (feature vectors extracted from recent Event history).
  2. Score incoming events against that baseline using an Isolation Forest.
  3. Emit an Anomaly record with an explanation of which features drove
     the score — never a bare number.

Oracle does NOT decide attacker intent (Strategist) or MITRE mapping (Athena).
It answers one question only: "is this statistically unusual, and why?"
"""
from __future__ import annotations

from app.agents.core.base import AgentContext, AgentResult, BaseAgent
from app.agents.core.bus import event_bus
from app.core.config import settings
from app.services.baseline import build_feature_vector
from app.services.anomaly_detector import AnomalyDetector

_detector = AnomalyDetector()


class OracleAgent(BaseAgent):
    name = "oracle"

    async def process(self, context: AgentContext) -> AgentResult:
        normalized_event = context.payload.get("normalized_event")
        if not normalized_event:
            return AgentResult(agent_name=self.name, success=False, error="no normalized_event in payload")

        entity_key = normalized_event.get("hostname") or normalized_event.get("username") or "unknown"
        features = build_feature_vector(normalized_event)
        score, contributing_features = await _detector.score(entity_key, features)

        is_anomalous = score >= settings.ANOMALY_SCORE_THRESHOLD
        explanation = (
            f"Behavior scored {score:.2f} against the rolling baseline for '{entity_key}'. "
            f"Most influential factors: {', '.join(contributing_features) or 'insufficient baseline history'}."
        )

        result_data = {
            "entity_key": entity_key,
            "anomaly_score": score,
            "is_anomalous": is_anomalous,
            "feature_vector": features,
            "explanation": explanation,
        }

        if is_anomalous:
            await event_bus.publish(
                channel=settings.CHANNEL_ANOMALIES,
                event_type="anomaly.detected",
                data=result_data,
            )

        return AgentResult(
            agent_name=self.name,
            success=True,
            data=result_data,
            reasoning=explanation,
            confidence=score,
        )
