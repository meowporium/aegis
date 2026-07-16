"""
MITRE ATT&CK Enterprise corpus ingestion for Athena's RAG collection.

Pulls the real, current ATT&CK Enterprise STIX 2.1 bundle from MITRE's
official CTI repository (https://github.com/mitre/cti) -- not a hard-coded
sample -- parses out every active (non-revoked, non-deprecated) technique
and sub-technique (~700 as of this writing), and upserts it into two places:

  1. Qdrant, for Athena's semantic retrieval.
  2. Postgres's `mitre_techniques` table, which `ThreatMitreMapping.technique_id`
     foreign-keys against. This second step matters: without it, the first
     time Strategist matched a technique outside the old 5-entry seed set,
     persisting that threat would fail with a foreign-key violation --
     `threat_service.py` writes ThreatMitreMapping rows assuming the
     referenced technique already exists in `mitre_techniques`.

Falls back to a tiny offline seed corpus if the live fetch fails (no
network, GitHub unreachable, etc.) so Athena still has *something* to
retrieve on an air-gapped or restricted-egress deployment -- a realistic
scenario for a security product. Re-run once connectivity is available.

Run:
    python -m app.rag.ingest
"""
from __future__ import annotations

import asyncio
import re
import uuid

import httpx
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database.session import AsyncSessionLocal
from app.models.threat import MitreTechnique
from app.rag.service import rag_service

ATTACK_BUNDLE_URL = (
    "https://raw.githubusercontent.com/mitre/cti/master/enterprise-attack/enterprise-attack.json"
)

# Deterministic point IDs so re-running ingestion updates existing Qdrant
# points instead of duplicating them, and future corpora (CVE/NIST/CERT,
# see ROADMAP.md) can't collide on the same ID space.
_ID_NAMESPACE = uuid.NAMESPACE_URL
_CITATION_PATTERN = re.compile(r"\(Citation:[^)]*\)")


def _stable_point_id(source: str, external_id: str) -> str:
    return str(uuid.uuid5(_ID_NAMESPACE, f"aegis:{source}:{external_id}"))


def _clean_description(text: str) -> str:
    """Strip inline (Citation: ...) reference markers -- they point at a
    separate bibliography, not content, and only add noise to embeddings."""
    return _CITATION_PATTERN.sub("", text).strip()


def _humanize_tactic(phase_name: str) -> str:
    return phase_name.replace("-", " ").title()


async def fetch_active_techniques() -> list[dict]:
    """Downloads the live ATT&CK Enterprise bundle (~45MB) and extracts
    every active technique/sub-technique as a flat dict."""
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.get(ATTACK_BUNDLE_URL)
        resp.raise_for_status()
        bundle = resp.json()

    techniques: list[dict] = []
    for obj in bundle.get("objects", []):
        if obj.get("type") != "attack-pattern":
            continue
        if obj.get("revoked") or obj.get("x_mitre_deprecated"):
            continue

        mitre_ref = next(
            (r for r in obj.get("external_references", []) if r.get("source_name") == "mitre-attack"),
            None,
        )
        if not mitre_ref or "external_id" not in mitre_ref:
            continue

        tactics = [
            _humanize_tactic(p["phase_name"])
            for p in obj.get("kill_chain_phases", [])
            if p.get("kill_chain_name") == "mitre-attack"
        ]

        techniques.append(
            {
                "technique_id": mitre_ref["external_id"],
                "name": obj["name"],
                "tactic": ", ".join(tactics) or "Unspecified",
                "description": _clean_description(obj.get("description", "")),
                "url": mitre_ref.get("url"),
            }
        )

    return techniques


def _upsert_qdrant(techniques: list[dict], batch_size: int = 64) -> None:
    for i in range(0, len(techniques), batch_size):
        batch = techniques[i : i + batch_size]
        documents = [
            {
                "id": _stable_point_id("mitre_attack", t["technique_id"]),
                "text": f"{t['name']} ({t['technique_id']}): {t['description']}",
                "metadata": {
                    "source": "mitre_attack",
                    "technique_id": t["technique_id"],
                    "name": t["name"],
                    "tactic": t["tactic"],
                },
            }
            for t in batch
        ]
        rag_service.upsert_documents(documents)
        print(f"  Qdrant: upserted {min(i + batch_size, len(techniques))}/{len(techniques)}")


async def _upsert_postgres(techniques: list[dict]) -> None:
    async with AsyncSessionLocal() as db:
        for t in techniques:
            stmt = pg_insert(MitreTechnique).values(
                technique_id=t["technique_id"],
                name=t["name"],
                tactic=t["tactic"],
                description=t["description"][:4000],
                url=t["url"],
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[MitreTechnique.technique_id],
                set_={
                    "name": stmt.excluded.name,
                    "tactic": stmt.excluded.tactic,
                    "description": stmt.excluded.description,
                    "url": stmt.excluded.url,
                    "updated_at": func.now(),
                },
            )
            await db.execute(stmt)
        await db.commit()
    print(f"  Postgres: upserted {len(techniques)} rows into mitre_techniques")


async def ingest_full_corpus() -> int:
    print(f"Fetching ATT&CK Enterprise bundle from {ATTACK_BUNDLE_URL} ...")
    techniques = await fetch_active_techniques()
    print(f"Parsed {len(techniques)} active techniques.")

    _upsert_qdrant(techniques)
    await _upsert_postgres(techniques)

    return len(techniques)


# --- Offline fallback -------------------------------------------------------

SEED_TECHNIQUES = [
    {
        "technique_id": "T1059.001",
        "name": "Command and Scripting Interpreter: PowerShell",
        "tactic": "Execution",
        "description": (
            "Adversaries may abuse PowerShell commands and scripts for execution. "
            "PowerShell is a powerful interactive command-line interface and scripting "
            "environment included in the Windows operating system, often used for "
            "living-off-the-land attacks that evade signature-based detection."
        ),
        "url": "https://attack.mitre.org/techniques/T1059/001/",
    },
    {
        "technique_id": "T1003.001",
        "name": "OS Credential Dumping: LSASS Memory",
        "tactic": "Credential Access",
        "description": (
            "Adversaries may attempt to access credential material stored in the "
            "process memory of the Local Security Authority Subsystem Service (lsass.exe) "
            "to obtain account login and credential material, normally in the form of a hash."
        ),
        "url": "https://attack.mitre.org/techniques/T1003/001/",
    },
    {
        "technique_id": "T1078",
        "name": "Valid Accounts",
        "tactic": "Defense Evasion, Persistence, Privilege Escalation, Initial Access",
        "description": (
            "Adversaries may obtain and abuse credentials of existing accounts as a means "
            "of gaining Initial Access, Persistence, Privilege Escalation, or Defense Evasion. "
            "This is difficult to detect because the activity blends in with legitimate use."
        ),
        "url": "https://attack.mitre.org/techniques/T1078/",
    },
    {
        "technique_id": "T1021.001",
        "name": "Remote Services: Remote Desktop Protocol",
        "tactic": "Lateral Movement",
        "description": (
            "Adversaries may use Valid Accounts to log into a computer using RDP to expand "
            "access, blending in with normal remote-administration traffic."
        ),
        "url": "https://attack.mitre.org/techniques/T1021/001/",
    },
    {
        "technique_id": "T1486",
        "name": "Data Encrypted for Impact",
        "tactic": "Impact",
        "description": (
            "Adversaries may encrypt data on target systems to interrupt availability, "
            "typically the final stage of a ransomware operation after data exfiltration."
        ),
        "url": "https://attack.mitre.org/techniques/T1486/",
    },
]


async def ingest_offline_seed_corpus() -> int:
    _upsert_qdrant(SEED_TECHNIQUES)
    await _upsert_postgres(SEED_TECHNIQUES)
    return len(SEED_TECHNIQUES)


async def _main() -> None:
    try:
        count = await ingest_full_corpus()
        print(f"\nDone. Ingested {count} MITRE ATT&CK Enterprise techniques.")
    except Exception as exc:  # noqa: BLE001
        print(f"\nCould not fetch the live ATT&CK bundle ({exc}).")
        print("Falling back to the offline seed corpus so Athena still has something to retrieve.")
        count = await ingest_offline_seed_corpus()
        print(f"Ingested {count} seed techniques. Re-run this script once network access is available.")


if __name__ == "__main__":
    asyncio.run(_main())
