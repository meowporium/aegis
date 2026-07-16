"""
Commander — Explanation, Reporting & Recommendation
--------------------------------------------------------
Responsibilities:
  1. Turn Strategist's structured threat into a clear, executive-readable
     explanation grounded in the actual evidence (never a hallucinated story —
     the prompt only supplies facts already produced upstream).
  2. Attach deterministic recommended actions (app/services/action_rules.py).
  3. Serve as the conversational interface for the AI Commander Chat, using
     Athena's RAG results as grounding for any follow-up question.

Commander is the last node in the pipeline and the only one that speaks
directly to a human analyst.
"""
from __future__ import annotations

from app.agents.core.base import AgentContext, AgentResult, BaseAgent
from app.services.action_rules import recommend_actions
from app.services.llm import llm_client

SYSTEM_PROMPT = """You are Commander, the executive-communication agent inside AEGIS,
an autonomous cyber-defense platform. You explain security threats to analysts and
executives in clear, precise language.

Rules:
- Only state facts present in the provided evidence. Never invent hosts, users, IPs,
  timestamps, or techniques that are not in the input.
- Always structure your explanation as: What happened -> Why we believe this -> What
  it means -> What we recommend.
- Keep it concise: 4-6 sentences unless asked for a full report.
- If confidence is low, say so plainly instead of overstating certainty.
"""


class CommanderAgent(BaseAgent):
    name = "commander"

    async def process(self, context: AgentContext) -> AgentResult:
        strategist_result = context.upstream.get("strategist")
        if not strategist_result or not strategist_result.success:
            return AgentResult(agent_name=self.name, success=False, error="Commander requires a Strategist result")

        threat_data = strategist_result.data
        actions = recommend_actions(
            mitre_mappings=threat_data.get("mitre_mappings", []),
            risk_score=threat_data.get("risk_score", 0.0),
        )

        user_prompt = self._build_prompt(threat_data)
        try:
            explanation = await llm_client.complete(SYSTEM_PROMPT, user_prompt)
        except Exception as exc:  # noqa: BLE001 — Ollama may not be running in this environment
            explanation = self._fallback_explanation(threat_data)
            explanation += f"\n\n[LLM narration unavailable, showing structured summary: {exc}]"

        return AgentResult(
            agent_name=self.name,
            success=True,
            data={
                "explanation": explanation,
                "recommended_actions": actions,
            },
            reasoning="Synthesized Strategist's findings into an evidence-grounded explanation and attached deterministic containment recommendations.",
            confidence=threat_data.get("confidence"),
        )

    @staticmethod
    def _build_prompt(threat_data: dict) -> str:
        mappings = threat_data.get("mitre_mappings", [])
        techniques = ", ".join(f"{m['name']} ({m['technique_id']})" for m in mappings) or "none identified"
        next_steps = ", ".join(p["technique_id"] for p in threat_data.get("predicted_next_steps", [])) or "none predicted"
        return (
            f"Threat title: {threat_data.get('title')}\n"
            f"Confidence: {threat_data.get('confidence'):.0%}\n"
            f"Risk score: {threat_data.get('risk_score')}/100\n"
            f"MITRE techniques matched: {techniques}\n"
            f"Predicted next attacker steps: {next_steps}\n\n"
            f"Write the executive explanation now."
        )

    @staticmethod
    def _fallback_explanation(threat_data: dict) -> str:
        mappings = threat_data.get("mitre_mappings", [])
        techniques = ", ".join(f"{m['name']} ({m['technique_id']})" for m in mappings) or "an unclassified pattern"
        return (
            f"AEGIS flagged {techniques} with {threat_data.get('confidence', 0):.0%} confidence "
            f"(risk score {threat_data.get('risk_score')}/100), based on behavioral deviation from baseline "
            f"correlated with matching MITRE ATT&CK technique signatures."
        )
