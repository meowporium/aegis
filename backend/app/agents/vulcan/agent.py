"""
Vulcan — SOAR Playbook Execution (FUTURE AGENT, NOT YET ACTIVE)
--------------------------------------------------------------------
Vulcan will consume approved RecommendedAction records and execute the
corresponding SOAR playbook (isolate host via EDR API, disable user via
IdP API, block IP via firewall API, etc).

This stub exists now so:
  - The Agent interface contract (BaseAgent) is proven across all 6 agents,
    not just the 5 active ones.
  - RecommendedAction.status already has EXECUTING/EXECUTED/FAILED states
    ready for Vulcan to write into.
  - The frontend can render a disabled "Auto-remediate (coming soon)" affordance
    without a future backend contract change.

DO NOT wire this into the live pipeline yet — every action must remain
human-approved until Vulcan has real playbook integrations and a kill switch.
"""
from __future__ import annotations

from app.agents.core.base import AgentContext, AgentResult, BaseAgent


class VulcanAgent(BaseAgent):
    name = "vulcan"

    async def process(self, context: AgentContext) -> AgentResult:
        return AgentResult(
            agent_name=self.name,
            success=False,
            error="Vulcan is not yet implemented. Approved actions currently require manual execution.",
            reasoning="Vulcan is a planned future agent for automated SOAR playbook execution.",
        )
