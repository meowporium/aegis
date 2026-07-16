"""
AEGIS Agent Interface
----------------------
Every agent (Sentinel, Oracle, Athena, Strategist, Commander, and future Vulcan)
implements BaseAgent. This is the seam that keeps agents isolated:

- Agents never import each other directly.
- Agents never share mutable state.
- Agents communicate ONLY through AgentContext (input) / AgentResult (output),
  which LangGraph passes between nodes, and through the Redis event bus for
  anything that needs to reach the frontend live (see agents/core/bus.py).

This means any agent can be replaced, mocked, or run standalone (e.g. for
testing Oracle's scoring without a live Sentinel feed) without touching the
others — the requirement of "isolated agents communicating through interfaces."
"""
from __future__ import annotations

import abc
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Optional

from loguru import logger


@dataclass
class AgentContext:
    """Immutable-in-spirit payload passed into an agent's run()."""
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    payload: dict[str, Any] = field(default_factory=dict)
    # accumulated outputs from upstream agents in this pipeline pass
    upstream: dict[str, "AgentResult"] = field(default_factory=dict)


@dataclass
class AgentResult:
    """Standard output envelope. `reasoning` is mandatory content, not decoration —
    it is what powers 'every AI decision must explain WHY'."""
    agent_name: str
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    reasoning: str = ""
    confidence: Optional[float] = None
    duration_ms: float = 0.0
    error: Optional[str] = None


class BaseAgent(abc.ABC):
    """Abstract base every AEGIS agent must extend."""

    name: str = "base"

    @abc.abstractmethod
    async def process(self, context: AgentContext) -> AgentResult:
        """Do the agent's actual work. Must not call other agents directly."""
        raise NotImplementedError

    async def run(self, context: AgentContext) -> AgentResult:
        """Wraps process() with timing, logging, and uniform error handling
        so every agent behaves the same way at the boundary."""
        start = time.perf_counter()
        logger.info(f"[{self.name}] starting | correlation_id={context.correlation_id}")
        try:
            result = await self.process(context)
            result.duration_ms = (time.perf_counter() - start) * 1000
            logger.info(
                f"[{self.name}] done in {result.duration_ms:.1f}ms | success={result.success}"
            )
            return result
        except Exception as exc:  # noqa: BLE001
            duration_ms = (time.perf_counter() - start) * 1000
            logger.exception(f"[{self.name}] failed: {exc}")
            return AgentResult(
                agent_name=self.name,
                success=False,
                error=str(exc),
                duration_ms=duration_ms,
            )
