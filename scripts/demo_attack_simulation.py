"""
Simulates a realistic intrusion so the AEGIS pipeline has something to detect
end-to-end during a demo, without needing a real EDR/firewall feed wired up.

Sequence: normal login noise on 'workstation-07' to build a baseline, then a
compressed kill chain (valid-account login -> PowerShell -> LSASS access ->
RDP lateral movement) so Oracle flags it, Athena maps it to MITRE, Strategist
predicts what's next, and Commander explains it.

Usage:
    python scripts/demo_attack_simulation.py --base-url http://localhost:8000/api/v1
"""
from __future__ import annotations

import argparse
import random
import time
from datetime import datetime, timedelta, timezone

import httpx

HOSTNAME = "workstation-07"
USERNAME = "j.martinez"


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _post(client: httpx.Client, base_url: str, occurred_at: datetime, source: str, event_type: str, payload: dict) -> None:
    body = {
        "occurred_at": _iso(occurred_at),
        "source": source,
        "event_type": event_type,
        "hostname": HOSTNAME,
        "username": USERNAME,
        "raw_payload": payload,
    }
    resp = client.post(f"{base_url}/events", json=body, timeout=10)
    resp.raise_for_status()


def build_baseline(client: httpx.Client, base_url: str, count: int = 25) -> None:
    print(f"Seeding {count} normal baseline events for {HOSTNAME}...")
    now = datetime.now(timezone.utc)
    for i in range(count):
        occurred_at = now - timedelta(minutes=(count - i) * 4)
        occurred_at = occurred_at.replace(hour=random.randint(8, 18))  # business hours
        _post(
            client,
            base_url,
            occurred_at,
            source="auth",
            event_type="login_success",
            payload={"success": True, "method": "password"},
        )
        time.sleep(0.05)


def run_attack_sequence(client: httpx.Client, base_url: str) -> None:
    print("Injecting compressed kill-chain sequence...")
    now = datetime.now(timezone.utc).replace(hour=3, minute=12)  # off-hours

    steps = [
        ("auth", "login_success", {"success": True, "method": "password", "note": "valid account, off-hours"}),
        ("edr", "process_create_from_office_doc", {"parent": "winword.exe", "child": "powershell.exe"}),
        ("edr", "lsass_access", {"process": "powershell.exe", "target": "lsass.exe", "access_mask": "0x1010"}),
        ("edr", "new_admin_account", {"process": "net.exe", "args": "user attacker Passw0rd! /add"}),
        ("netflow", "rdp_connection", {"dest_port": 3389, "dest_host": "fileserver-02"}),
    ]

    for i, (source, event_type, payload) in enumerate(steps):
        occurred_at = now + timedelta(seconds=i * 30)
        _post(client, base_url, occurred_at, source, event_type, payload)
        print(f"  -> posted {event_type}")
        time.sleep(0.3)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000/api/v1")
    parser.add_argument("--skip-baseline", action="store_true", help="skip baseline seeding, just run the attack")
    args = parser.parse_args()

    with httpx.Client() as client:
        if not args.skip_baseline:
            build_baseline(client, args.base_url)
        run_attack_sequence(client, args.base_url)

    print("\nDone. Watch the Threat Feed / Dashboard — AEGIS should surface a threat within a few seconds.")


if __name__ == "__main__":
    main()
