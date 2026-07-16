"""
Maps a Threat's MITRE techniques + severity to recommended containment actions.

Deliberately rule-based rather than LLM-generated: containment actions have
real consequences, so the recommendation must be deterministic, auditable,
and testable. The LLM (Commander) explains and prioritizes in natural
language; it does not invent the action set.

Two tiers, checked in order:
  1. Technique-level overrides (_TECHNIQUE_ACTION_MAP) for the handful of
     techniques worth a specific, hand-tuned response.
  2. Tactic-level defaults (_TACTIC_ACTION_MAP) for everything else. This
     tier exists because Athena's corpus now covers the full ATT&CK
     Enterprise matrix (~700 techniques, see rag/ingest.py) -- hand-authoring
     a technique-level rule for each one isn't tractable, but there are only
     ~14 tactics, so mapping at that grain gives every matched technique a
     sensible action instead of silently falling through to "notify analyst"
     for anything outside the original 5-technique seed set.
"""
from __future__ import annotations

from app.models.enums import ActionType

_TECHNIQUE_ACTION_MAP: dict[str, list[ActionType]] = {
    "T1003.001": [ActionType.SNAPSHOT_FORENSICS, ActionType.ISOLATE_HOST],
    "T1059.001": [ActionType.KILL_PROCESS, ActionType.ISOLATE_HOST],
    "T1078": [ActionType.DISABLE_USER, ActionType.REVOKE_TOKEN],
    "T1021.001": [ActionType.ISOLATE_HOST, ActionType.BLOCK_IP],
    "T1486": [ActionType.ISOLATE_HOST, ActionType.SNAPSHOT_FORENSICS],
}

_TACTIC_ACTION_MAP: dict[str, list[ActionType]] = {
    "Reconnaissance": [ActionType.NOTIFY_ANALYST],
    "Resource Development": [ActionType.NOTIFY_ANALYST],
    "Initial Access": [ActionType.BLOCK_IP, ActionType.DISABLE_USER],
    "Execution": [ActionType.KILL_PROCESS, ActionType.SNAPSHOT_FORENSICS],
    "Persistence": [ActionType.SNAPSHOT_FORENSICS, ActionType.DISABLE_USER],
    "Privilege Escalation": [ActionType.ISOLATE_HOST, ActionType.SNAPSHOT_FORENSICS],
    "Defense Evasion": [ActionType.SNAPSHOT_FORENSICS, ActionType.NOTIFY_ANALYST],
    "Credential Access": [ActionType.SNAPSHOT_FORENSICS, ActionType.REVOKE_TOKEN],
    "Discovery": [ActionType.NOTIFY_ANALYST],
    "Lateral Movement": [ActionType.ISOLATE_HOST, ActionType.BLOCK_IP],
    "Collection": [ActionType.SNAPSHOT_FORENSICS, ActionType.NOTIFY_ANALYST],
    "Command And Control": [ActionType.BLOCK_IP, ActionType.ISOLATE_HOST],
    "Exfiltration": [ActionType.BLOCK_IP, ActionType.ISOLATE_HOST],
    "Impact": [ActionType.ISOLATE_HOST, ActionType.SNAPSHOT_FORENSICS],
}


def recommend_actions(mitre_mappings: list[dict], risk_score: float) -> list[dict]:
    """mitre_mappings: Athena's matches, each with at least technique_id and
    (usually) tactic -- see agents/athena/agent.py."""
    actions: list[dict] = []
    seen: set[ActionType] = set()

    for mapping in mitre_mappings:
        technique_id = mapping.get("technique_id")
        rule_actions = _TECHNIQUE_ACTION_MAP.get(technique_id)
        source = f"observed technique {technique_id}"

        if not rule_actions:
            # No hand-tuned rule for this specific technique -- fall back to
            # its tactic. A technique can map to multiple tactics (e.g.
            # "Privilege Escalation, Persistence"); use the first, since
            # that's ATT&CK's primary classification for the technique.
            tactic = (mapping.get("tactic") or "").split(",")[0].strip()
            rule_actions = _TACTIC_ACTION_MAP.get(tactic)
            source = f"the '{tactic}' tactic (no technique-specific rule yet for {technique_id})"

        for action_type in rule_actions or []:
            if action_type in seen:
                continue
            seen.add(action_type)
            actions.append(
                {
                    "action_type": action_type,
                    "rationale": f"Recommended in response to {source}.",
                    "priority": 1 if risk_score >= 80 else (2 if risk_score >= 60 else 3),
                    "requires_approval": True,
                }
            )

    if not actions:
        actions.append(
            {
                "action_type": ActionType.NOTIFY_ANALYST,
                "rationale": "No high-confidence technique or tactic match; route to an analyst for triage.",
                "priority": 3,
                "requires_approval": False,
            }
        )

    return actions
