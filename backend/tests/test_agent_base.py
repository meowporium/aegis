"""
Foundation-scope test: proves the agent isolation contract works end-to-end
using in-memory fakes, with zero external services (no Postgres/Neo4j/Qdrant/
Ollama required). Expand with real integration tests once services are wired
in CI.
"""
import pytest

from app.agents.core.base import AgentContext, AgentResult, BaseAgent


class _EchoAgent(BaseAgent):
    name = "echo"

    async def process(self, context: AgentContext) -> AgentResult:
        return AgentResult(
            agent_name=self.name,
            success=True,
            data={"echo": context.payload.get("message")},
            reasoning="Echoed the input message back verbatim.",
            confidence=1.0,
        )


class _FailingAgent(BaseAgent):
    name = "failing"

    async def process(self, context: AgentContext) -> AgentResult:
        raise RuntimeError("simulated failure")


@pytest.mark.asyncio
async def test_agent_run_success_envelope():
    agent = _EchoAgent()
    ctx = AgentContext(payload={"message": "hello aegis"})
    result = await agent.run(ctx)

    assert result.success is True
    assert result.data["echo"] == "hello aegis"
    assert result.reasoning  # every agent result must explain WHY
    assert result.duration_ms >= 0


@pytest.mark.asyncio
async def test_agent_run_failure_is_captured_not_raised():
    agent = _FailingAgent()
    ctx = AgentContext()
    result = await agent.run(ctx)

    assert result.success is False
    assert "simulated failure" in result.error
