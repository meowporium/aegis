"""
Sentinel — Collection & Normalization
---------------------------------------
Responsibilities:
  1. Accept raw telemetry (pushed via /api/v1/events or tailed from a log source)
  2. Parse/normalize into the AEGIS Event schema (see app/schemas/event.py)
  3. Persist the Event and publish it on CHANNEL_RAW_EVENTS for downstream
     agents (Oracle) and the live Threat Feed UI.

Sentinel deliberately does NOT score or interpret events — that's Oracle's job.
Keeping this boundary is what lets each agent be tested/replaced independently.
"""
from __future__ import annotations

from app.agents.core.base import AgentContext, AgentResult, BaseAgent
from app.agents.core.bus import event_bus
from app.core.config import settings
from app.services.parsers import normalize_raw_event


class SentinelAgent(BaseAgent):
    name = "sentinel"

    async def process(self, context: AgentContext) -> AgentResult:
        raw_event = context.payload.get("raw_event")
        if not raw_event:
            return AgentResult(agent_name=self.name, success=False, error="no raw_event in payload")

        normalized = normalize_raw_event(raw_event)

        await event_bus.publish(
            channel=settings.CHANNEL_RAW_EVENTS,
            event_type="event.ingested",
            data=normalized,
        )

        return AgentResult(
            agent_name=self.name,
            success=True,
            data={"normalized_event": normalized},
            reasoning=(
                f"Parsed a '{normalized.get('event_type')}' event from source "
                f"'{normalized.get('source')}' and normalized it to the AEGIS schema."
            ),
        )
