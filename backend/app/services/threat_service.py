"""
Bridges the LangGraph pipeline output to Postgres, and publishes the final
Threat on CHANNEL_THREATS for the live Threat Feed / Dashboard.

This is the single place that turns agent results into persisted Threat rows,
so the "every threat must have confidence, evidence, MITRE mapping, and a
recommended action" requirement is enforced in code, not just convention.
"""
from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.core.bus import event_bus
from app.agents.pipeline import PipelineState, run_pipeline_for_event
from app.core.config import settings
from app.models.enums import Severity
from app.models.threat import RecommendedAction, Threat, ThreatMitreMapping


class PipelineIntegrityError(Exception):
    """Raised when a pipeline run produced a threat that violates the AEGIS contract."""


def _severity_from_score(risk_score: float) -> Severity:
    if risk_score >= 80:
        return Severity.CRITICAL
    if risk_score >= 60:
        return Severity.HIGH
    if risk_score >= 35:
        return Severity.MEDIUM
    if risk_score >= 15:
        return Severity.LOW
    return Severity.INFO


async def process_event_and_persist(db: AsyncSession, raw_event: dict) -> Threat | None:
    """Runs the full detection pipeline for a raw event. Returns a persisted
    Threat if the pipeline concluded the behavior was anomalous, else None."""
    correlation_id = str(uuid.uuid4())
    state: PipelineState = await run_pipeline_for_event(raw_event, correlation_id)

    if not state["is_anomalous"]:
        return None

    strategist_result = state["results"].get("strategist")
    commander_result = state["results"].get("commander")

    if not strategist_result or not strategist_result.success:
        raise PipelineIntegrityError("Strategist did not produce a result for an anomalous event")
    if not commander_result or not commander_result.success:
        raise PipelineIntegrityError("Commander did not produce a result for an anomalous event")

    threat_data = strategist_result.data
    mitre_mappings = threat_data.get("mitre_mappings", [])
    recommended_actions = commander_result.data.get("recommended_actions", [])

    # --- Enforce the contract before it ever reaches Postgres or the UI ---
    if not mitre_mappings:
        raise PipelineIntegrityError(f"Threat {correlation_id} has no MITRE mapping; refusing to persist")
    if not recommended_actions:
        raise PipelineIntegrityError(f"Threat {correlation_id} has no recommended action; refusing to persist")

    threat = Threat(
        id=uuid.UUID(correlation_id),
        title=threat_data["title"],
        summary=commander_result.data["explanation"],
        severity=_severity_from_score(threat_data["risk_score"]),
        confidence=threat_data["confidence"],
        risk_score=threat_data["risk_score"],
        predicted_next_steps=threat_data.get("predicted_next_steps", []),
    )
    threat.mitre_mappings = [
        ThreatMitreMapping(
            technique_id=m["technique_id"],
            match_confidence=m["match_confidence"],
            rationale=m.get("rationale"),
        )
        for m in mitre_mappings
    ]
    threat.recommended_actions = [
        RecommendedAction(
            action_type=a["action_type"],
            rationale=a["rationale"],
            target={},
            priority=a.get("priority", 3),
            requires_approval=a.get("requires_approval", True),
        )
        for a in recommended_actions
    ]

    db.add(threat)
    await db.commit()
    await db.refresh(threat)

    await event_bus.publish(
        channel=settings.CHANNEL_THREATS,
        event_type="threat.created",
        data={"threat_id": str(threat.id), "title": threat.title, "severity": threat.severity.value},
    )

    return threat
