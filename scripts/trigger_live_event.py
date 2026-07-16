import requests
import json
import time

API_URL = "http://localhost:8000/api/v1/events"

payload = {
    "hostname": "ws-001",
    "source": "edr",
    "event_type": "process_create",
    "raw_payload": {
        "process": "lsass.exe",
        "user": "SYSTEM",
        "parent": "cmd.exe",
        "cmdline": "procdump.exe -ma lsass.exe lsass.dmp"
    },
    "occurred_at": "2026-07-16T12:00:00Z"
}

print(f"Triggering live pipeline event to {API_URL}...")
try:
    response = requests.post(API_URL, json=payload)
    if response.status_code in (200, 202):
        print("✅ Event accepted! Watch your Threat Feed dashboard.")
        print(response.json())
    else:
        print(f"❌ Failed to trigger event. Status code: {response.status_code}")
        print(response.text)
except Exception as e:
    print(f"❌ Error connecting to backend: {e}")
