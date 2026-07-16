from fastapi import APIRouter

from app.models.enums import AgentName
from app.schemas.agent import AgentStatusOut

router = APIRouter()

# Foundation scope: static roster reflecting which agents are wired into the
# live pipeline vs. planned. Replace with real last-run telemetry pulled from
# AgentRun (app/models/agent.py) once the pipeline has run history to report.
_AGENT_ROSTER = [
    {"agent": AgentName.SENTINEL, "status": "idle", "detail": "Collects and normalizes telemetry"},
    {"agent": AgentName.ORACLE, "status": "idle", "detail": "Behavioral anomaly detection"},
    {"agent": AgentName.ATHENA, "status": "idle", "detail": "MITRE/CVE/NIST RAG retrieval"},
    {"agent": AgentName.STRATEGIST, "status": "idle", "detail": "Attacker intent prediction"},
    {"agent": AgentName.COMMANDER, "status": "idle", "detail": "Explanation & recommendations"},
    {"agent": AgentName.VULCAN, "status": "not_implemented", "detail": "SOAR execution (future agent)"},
]


@router.get("/status", response_model=list[AgentStatusOut])
async def get_agent_status():
    return _AGENT_ROSTER
