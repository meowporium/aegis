export type Severity = "info" | "low" | "medium" | "high" | "critical";
export type ThreatStatus =
  | "new"
  | "triaging"
  | "confirmed"
  | "contained"
  | "false_positive"
  | "resolved";
export type ActionStatus =
  | "recommended"
  | "approved"
  | "executing"
  | "executed"
  | "rejected"
  | "failed";
export type ActionType =
  | "isolate_host"
  | "disable_user"
  | "block_ip"
  | "kill_process"
  | "revoke_token"
  | "snapshot_forensics"
  | "notify_analyst";
export type AgentName =
  | "sentinel"
  | "oracle"
  | "athena"
  | "strategist"
  | "commander"
  | "vulcan";

export interface MitreMapping {
  technique_id: string;
  match_confidence: number;
  rationale?: string;
}

export interface RecommendedAction {
  id: string;
  action_type: ActionType;
  status: ActionStatus;
  rationale: string;
  target: Record<string, unknown>;
  priority: number;
  requires_approval: boolean;
}

export interface Threat {
  id: string;
  title: string;
  summary: string;
  severity: Severity;
  status: ThreatStatus;
  confidence: number; // 0-1
  risk_score: number; // 0-100
  host_id?: string | null;
  identity_id?: string | null;
  predicted_next_steps: { technique_id: string; likelihood: number }[];
  mitre_mappings: MitreMapping[];
  recommended_actions: RecommendedAction[];
  created_at: string;
  updated_at: string;
}

export interface AgentStatus {
  agent: AgentName;
  status: "idle" | "running" | "success" | "error" | "not_implemented";
  last_run_at?: string | null;
  last_duration_ms?: number | null;
  detail?: string | null;
}

export interface Host {
  id: string;
  hostname: string;
  ip_address?: string | null;
  os_platform?: string | null;
  criticality: string;
  is_isolated: boolean;
  risk_score: number;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  citations: { technique_id: string; source: string; score: number }[];
  created_at: string;
}

/** WebSocket envelope — matches app/websocket/routes.py exactly */
export interface LiveEvent<T = unknown> {
  event_type:
    | "event.ingested"
    | "anomaly.detected"
    | "threat.created"
    | "agent.status";
  timestamp: string;
  data: T;
}
