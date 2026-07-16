import enum


class Severity(str, enum.Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatStatus(str, enum.Enum):
    NEW = "new"
    TRIAGING = "triaging"
    CONFIRMED = "confirmed"
    CONTAINED = "contained"
    FALSE_POSITIVE = "false_positive"
    RESOLVED = "resolved"


class ActionStatus(str, enum.Enum):
    RECOMMENDED = "recommended"
    APPROVED = "approved"
    EXECUTING = "executing"
    EXECUTED = "executed"
    REJECTED = "rejected"
    FAILED = "failed"


class ActionType(str, enum.Enum):
    ISOLATE_HOST = "isolate_host"
    DISABLE_USER = "disable_user"
    BLOCK_IP = "block_ip"
    KILL_PROCESS = "kill_process"
    REVOKE_TOKEN = "revoke_token"
    SNAPSHOT_FORENSICS = "snapshot_forensics"
    NOTIFY_ANALYST = "notify_analyst"


class AgentName(str, enum.Enum):
    SENTINEL = "sentinel"
    ORACLE = "oracle"
    ATHENA = "athena"
    STRATEGIST = "strategist"
    COMMANDER = "commander"
    VULCAN = "vulcan"


class EventSource(str, enum.Enum):
    EDR = "edr"
    FIREWALL = "firewall"
    AUTH = "auth"
    DNS = "dns"
    CLOUD_TRAIL = "cloud_trail"
    NETFLOW = "netflow"
    SYSLOG = "syslog"
    SYNTHETIC = "synthetic"  # for demo/replay data
