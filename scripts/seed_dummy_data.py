#!/usr/bin/env python3
import asyncio
import random
import sys
import os
import uuid
from datetime import datetime, timedelta, timezone

BACKEND = os.path.join(os.path.dirname(__file__), "..", "backend")
sys.path.insert(0, os.path.abspath(BACKEND))

from app.core.config import settings
from app.database.session import engine, Base
from app.models.telemetry import Event
from app.models.entities import Host
from app.models.threat import ThreatMitreMapping, RecommendedAction, Threat
from app.models.enums import Severity, ThreatStatus, ActionStatus, ActionType, EventSource
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

HOSTS = [
    {"hostname": "ws-001",  "ip": "10.0.1.10", "os": "Windows 11",          "role": "workstation"},
    {"hostname": "ws-002",  "ip": "10.0.1.11", "os": "Windows 10",          "role": "workstation"},
    {"hostname": "ws-003",  "ip": "10.0.1.12", "os": "Windows 11",          "role": "workstation"},
    {"hostname": "srv-dc1", "ip": "10.0.2.10", "os": "Windows Server 2022", "role": "domain-controller"},
    {"hostname": "srv-fs1", "ip": "10.0.2.11", "os": "Windows Server 2019", "role": "file-server"},
    {"hostname": "srv-web", "ip": "10.0.3.10", "os": "Ubuntu 22.04",        "role": "web-server"},
    {"hostname": "srv-db",  "ip": "10.0.3.11", "os": "Ubuntu 22.04",        "role": "database-server"},
    {"hostname": "jump-01", "ip": "10.0.4.10", "os": "Windows Server 2022", "role": "jump-host"},
]

EVENT_TEMPLATES = [
    {"event_type": "process_create",    "severity": "low",
     "raw": {"process": "chrome.exe", "user": "alice", "parent": "explorer.exe"}},
    {"event_type": "network_connection","severity": "low",
     "raw": {"dst_ip": "8.8.8.8", "dst_port": 443, "proto": "HTTPS"}},
    {"event_type": "file_access",       "severity": "low",
     "raw": {"path": "C:\\Users\\alice\\Documents\\report.docx", "action": "read"}},
    {"event_type": "user_logon",        "severity": "low",
     "raw": {"user": "alice", "logon_type": "interactive", "src": "console"}},
    {"event_type": "process_create",    "severity": "medium",
     "raw": {"process": "cmd.exe", "user": "bob", "parent": "winword.exe",
             "cmdline": "cmd /c whoami & net user"}},
    {"event_type": "network_connection","severity": "medium",
     "raw": {"dst_ip": "185.220.101.45", "dst_port": 4444, "proto": "TCP",
             "note": "known-TOR-exit"}},
    {"event_type": "registry_write",    "severity": "medium",
     "raw": {"key": "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run",
             "value": "updater.exe", "user": "system"}},
    {"event_type": "process_create",    "severity": "high",
     "raw": {"process": "lsass.exe", "user": "SYSTEM", "parent": "cmd.exe",
             "cmdline": "procdump.exe -ma lsass.exe lsass.dmp",
             "note": "credential-dump-T1003.001"}},
    {"event_type": "lateral_movement",  "severity": "high",
     "raw": {"src_host": "ws-001", "dst_host": "srv-dc1",
             "method": "PsExec", "user": "administrator",
             "note": "off-hours lateral movement"}},
    {"event_type": "data_exfiltration", "severity": "critical",
     "raw": {"dst_ip": "45.33.32.156", "bytes_out": 524288000,
             "proto": "FTP", "note": "500MB upload to unknown external"}},
]

THREATS = [
    {
        "title": "Off-hours LSASS credential dump detected on ws-001",
        "severity": "critical",
        "confidence": 0.94,
        "anomaly_score": 0.91,
        "reasoning": (
            "Oracle flagged an Isolation Forest anomaly score of 0.91 on ws-001 at 02:17 local time "
            "(4.3σ above the rolling baseline for this entity). Procdump.exe spawned from cmd.exe "
            "with lsass.exe as target — a textbook credential-dumping pattern. Athena matched "
            "T1003.001 (OS Credential Dumping: LSASS Memory) with cosine similarity 0.94."
        ),
        "mitre": [("T1003.001", "OS Credential Dumping: LSASS Memory"),
                  ("T1059.003", "Command and Scripting Interpreter: Windows Command Shell")],
        "actions": ["Isolate ws-001 from network immediately",
                    "Revoke and rotate all credentials visible to ws-001",
                    "Collect memory image for forensics before isolation"],
    },
    {
        "title": "PsExec lateral movement from ws-001 to srv-dc1",
        "severity": "critical",
        "confidence": 0.89,
        "anomaly_score": 0.87,
        "reasoning": (
            "Strategist's kill-chain graph predicts lateral movement as the next step following "
            "T1003.001 credential dump with 89% confidence. PsExec connection to the domain "
            "controller at 02:19 confirms the prediction. Neo4j attack graph edge: "
            "ws-001 →[LATERAL_MOVE]→ srv-dc1."
        ),
        "mitre": [("T1021.002", "Remote Services: SMB/Windows Admin Shares"),
                  ("T1570",     "Lateral Tool Transfer")],
        "actions": ["Block SMB (445) between workstations and srv-dc1 at the firewall",
                    "Force re-authentication on srv-dc1",
                    "Review all Active Directory changes since 02:00"],
    },
    {
        "title": "Suspicious macro execution in winword.exe on ws-002",
        "severity": "high",
        "confidence": 0.82,
        "anomaly_score": 0.79,
        "reasoning": (
            "cmd.exe spawned by winword.exe running whoami and net user is a known initial-access "
            "pattern for phishing-delivered macro documents. Anomaly score 0.79 on ws-002; "
            "no baseline entry for cmd.exe as a child of winword.exe in 90-day history."
        ),
        "mitre": [("T1566.001", "Phishing: Spearphishing Attachment"),
                  ("T1059.003", "Command and Scripting Interpreter: Windows Command Shell")],
        "actions": ["Quarantine the Office document and email that delivered it",
                    "Scan ws-002 with AV at memory level",
                    "Block outbound connections from ws-002 pending investigation"],
    },
    {
        "title": "Outbound connection to known Tor exit node from ws-003",
        "severity": "high",
        "confidence": 0.78,
        "anomaly_score": 0.76,
        "reasoning": (
            "TCP connection from ws-003 to 185.220.101.45:4444, a known Tor exit node in the "
            "threat-intel feed. This port/IP combination has a 0% base rate in the 30-day "
            "baseline for ws-003."
        ),
        "mitre": [("T1071.001", "Application Layer Protocol: Web Protocols"),
                  ("T1090.003", "Proxy: Multi-hop Proxy")],
        "actions": ["Block egress to 185.220.101.45 at perimeter firewall",
                    "Audit all processes with outbound connections on ws-003",
                    "Check for matching IOCs in EDR telemetry"],
    },
    {
        "title": "Persistence via Run key registry modification on ws-001",
        "severity": "medium",
        "confidence": 0.71,
        "anomaly_score": 0.68,
        "reasoning": (
            "HKLM Run key write of updater.exe at 02:15 on ws-001, two minutes before the "
            "LSASS dump. This is consistent with T1547.001 persistence established before "
            "the attacker moved laterally."
        ),
        "mitre": [("T1547.001", "Boot or Logon Autostart Execution: Registry Run Keys")],
        "actions": ["Remove the Run key entry",
                    "Hash and analyze updater.exe",
                    "Search for updater.exe on all other hosts"],
    },
    {
        "title": "Large outbound data transfer to unknown IP from srv-db",
        "severity": "critical",
        "confidence": 0.96,
        "anomaly_score": 0.94,
        "reasoning": (
            "500MB FTP upload from srv-db to 45.33.32.156 at 03:45, an IP with no prior "
            "appearance in the 90-day baseline. The volume is 47× the 99th-percentile daily "
            "egress for this host. High-confidence exfiltration pattern."
        ),
        "mitre": [("T1048.003", "Exfiltration Over Alternative Protocol: Exfiltration Over Unencrypted Non-C2 Protocol"),
                  ("T1005",     "Data from Local System")],
        "actions": ["Block egress from srv-db immediately",
                    "Engage DLP to inspect what data was transferred",
                    "Preserve network logs for forensic chain-of-custody"],
    },
    {
        "title": "Unusual PowerShell execution on jump-01",
        "severity": "medium",
        "confidence": 0.65,
        "anomaly_score": 0.61,
        "reasoning": (
            "Encoded PowerShell (-EncodedCommand) spawned from svchost.exe on jump-01. "
            "Encoded commands are a common obfuscation technique; base rate for this pattern "
            "is 0 in 60-day baseline. Confidence moderate due to limited context."
        ),
        "mitre": [("T1059.001", "Command and Scripting Interpreter: PowerShell"),
                  ("T1027",     "Obfuscated Files or Information")],
        "actions": ["Decode and analyze the PowerShell payload",
                    "Check for child processes spawned by PowerShell",
                    "Review all recent logins to jump-01"],
    },
    {
        "title": "Kerberoasting attempt against srv-dc1",
        "severity": "high",
        "confidence": 0.85,
        "anomaly_score": 0.83,
        "reasoning": (
            "Spike in Kerberos TGS requests (RC4 encryption) for service accounts on srv-dc1 "
            "at 02:22 from ws-001 — immediately after the lateral movement event. 23 TGS "
            "requests in 8 seconds; baseline is <1 per hour for this source."
        ),
        "mitre": [("T1558.003", "Steal or Forge Kerberos Tickets: Kerberoasting")],
        "actions": ["Reset passwords for all targeted service accounts",
                    "Enable AES-only Kerberos on service accounts",
                    "Review all TGS activity from ws-001 in the past 24h"],
    },
    {
        "title": "New local admin account created on srv-fs1",
        "severity": "high",
        "confidence": 0.80,
        "anomaly_score": 0.77,
        "reasoning": (
            "Local administrator account 'svc_backup_2' created on srv-fs1 at 02:31 via "
            "net user command. No change-management ticket matches this activity. "
            "Consistent with attacker establishing persistence after lateral movement."
        ),
        "mitre": [("T1136.001", "Create Account: Local Account")],
        "actions": ["Disable svc_backup_2 immediately",
                    "Audit all local accounts on all servers",
                    "Enable alerting on all future local account creations"],
    },
    {
        "title": "Shadow copy deletion on srv-fs1",
        "severity": "critical",
        "confidence": 0.93,
        "anomaly_score": 0.91,
        "reasoning": (
            "vssadmin.exe delete shadows /all /quiet executed on srv-fs1 at 02:35. "
            "This is a pre-ransomware indicator; shadow copy deletion occurs in 95%+ of "
            "ransomware kill chains to prevent recovery. Treat as imminent ransomware."
        ),
        "mitre": [("T1490", "Inhibit System Recovery")],
        "actions": ["Isolate srv-fs1 from network immediately",
                    "Initiate incident response — potential ransomware imminent",
                    "Verify offline backup integrity before any remediation"],
    },
    {
        "title": "DNS tunneling detected from srv-web",
        "severity": "medium",
        "confidence": 0.69,
        "anomaly_score": 0.66,
        "reasoning": (
            "Unusually high volume of TXT DNS queries with long subdomain strings from srv-web "
            "to an external resolver not in the approved DNS list. Pattern matches known DNS "
            "tunneling tools (iodine, dnscat2). Moderate confidence — requires analyst review."
        ),
        "mitre": [("T1071.004", "Application Layer Protocol: DNS"),
                  ("T1048",     "Exfiltration Over Alternative Protocol")],
        "actions": ["Block external DNS from srv-web; force DNS through internal resolver",
                    "Capture and analyze DNS query payloads",
                    "Scan srv-web for C2 implants"],
    },
    {
        "title": "WMI remote execution on srv-dc1",
        "severity": "high",
        "confidence": 0.77,
        "anomaly_score": 0.74,
        "reasoning": (
            "WMI process creation (wmiprvse.exe → cmd.exe) on srv-dc1 from a remote source "
            "at 02:40. Remote WMI execution is rarely used in this environment (base rate: "
            "0 in 60 days). Likely the attacker establishing command-and-control on the DC."
        ),
        "mitre": [("T1047", "Windows Management Instrumentation"),
                  ("T1021",  "Remote Services")],
        "actions": ["Block WMI remotely via firewall (TCP 135, dynamic RPC ports)",
                    "Terminate the WMI session and identify parent process",
                    "Pull forensic artifacts from srv-dc1 immediately"],
    },
]

async def seed(session: AsyncSession) -> None:
    now = datetime.now(timezone.utc)

    print("→ Clearing existing data…")
    await session.execute(text("TRUNCATE hosts CASCADE"))
    await session.commit()

    print("→ Creating hosts…")
    host_objects: dict[str, Host] = {}
    for h in HOSTS:
        host = Host(
            id=uuid.uuid4(),
            hostname=h["hostname"],
            ip_address=h["ip"],
            os_platform=h["os"],
            criticality="medium" if h["role"] != "domain-controller" else "high",
            risk_score=round(random.uniform(10.0, 90.0), 1),
            tags={"role": h["role"]},
        )
        session.add(host)
        host_objects[h["hostname"]] = host

    await session.flush()

    print("→ Creating events…")
    for _ in range(120):
        template = random.choice(EVENT_TEMPLATES)
        host = random.choice(list(host_objects.values()))
        ts = now - timedelta(hours=random.uniform(0, 48), minutes=random.uniform(0, 59))
        event = Event(
            id=uuid.uuid4(),
            host_id=host.id,
            occurred_at=ts,
            source=EventSource.EDR,
            event_type=template["event_type"],
            raw_payload=template["raw"],
            normalized=template["raw"],
        )
        session.add(event)

    await session.flush()

    print("→ Creating threats…")
    for t in THREATS:
        host = random.choice(list(host_objects.values()))
        ts = now - timedelta(hours=random.uniform(0, 24))
        threat = Threat(
            id=uuid.uuid4(),
            host_id=host.id,
            title=t["title"],
            summary=t["reasoning"],
            severity=Severity(t["severity"]),
            status=ThreatStatus.NEW,
            confidence=t["confidence"],
            risk_score=round(t["anomaly_score"] * 100, 1),
            anomaly_ids=[],
            predicted_next_steps=[],
        )
        session.add(threat)
        await session.flush()

        for tech_id, tech_name in t["mitre"]:
            session.add(ThreatMitreMapping(
                id=uuid.uuid4(),
                threat_id=threat.id,
                technique_id=tech_id,
                match_confidence=round(random.uniform(0.72, 0.97), 2),
                rationale=f"Athena matched technique {tech_name} with high confidence.",
            ))

        for action_text in t["actions"]:
            action_type = ActionType.NOTIFY_ANALYST
            if "Isolate" in action_text:
                action_type = ActionType.ISOLATE_HOST
            elif "Revoke" in action_text or "Reset" in action_text:
                action_type = ActionType.REVOKE_TOKEN
            elif "Block" in action_text:
                action_type = ActionType.BLOCK_IP

            session.add(RecommendedAction(
                id=uuid.uuid4(),
                threat_id=threat.id,
                action_type=action_type,
                status=ActionStatus.RECOMMENDED,
                rationale=action_text,
                target={"host_id": str(host.id)},
                priority=1.0 if t["severity"] == "critical" else 3.0,
                requires_approval=True
            ))

    await session.commit()
    print("✓ Dummy data committed.")

async def main() -> None:
    print(f"Connecting to Postgres at {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}…")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed(session)
    await engine.dispose()
    print("\nDone! Open http://localhost:3000 to see the data.")

if __name__ == "__main__":
    asyncio.run(main())
