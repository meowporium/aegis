"""
Source-specific parsers that normalize raw log formats (EDR, firewall, auth,
DNS, cloud trail, netflow, syslog) into a single flat AEGIS event schema.

Foundation scope: implement a generic passthrough + a couple of concrete
parsers (auth, EDR-process) as reference implementations. Add one parser per
source as real log samples become available — each should be a pure function
raw_dict -> normalized_dict so it's trivially unit-testable.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _base_fields(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "occurred_at": raw.get("timestamp") or datetime.now(timezone.utc).isoformat(),
        "source": raw.get("source", "syslog"),
        "hostname": raw.get("hostname") or raw.get("host") or raw.get("computer_name"),
        "username": raw.get("username") or raw.get("user") or raw.get("account_name"),
    }


def parse_auth_event(raw: dict[str, Any]) -> dict[str, Any]:
    base = _base_fields(raw)
    base.update(
        {
            "event_type": "login_success" if raw.get("success") else "login_failure",
            "raw_payload": raw,
        }
    )
    return base


def parse_edr_event(raw: dict[str, Any]) -> dict[str, Any]:
    base = _base_fields(raw)
    base.update(
        {
            "event_type": raw.get("action", "process_event"),  # process_create, process_terminate, file_write...
            "raw_payload": raw,
        }
    )
    return base


PARSERS = {
    "auth": parse_auth_event,
    "edr": parse_edr_event,
}


def normalize_raw_event(raw: dict[str, Any]) -> dict[str, Any]:
    """Dispatch to a source-specific parser, falling back to a generic passthrough."""
    source = raw.get("source", "syslog")
    parser = PARSERS.get(source)
    if parser:
        return parser(raw)

    base = _base_fields(raw)
    base.update({"event_type": raw.get("event_type", "unknown"), "raw_payload": raw})
    return base
