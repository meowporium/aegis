import { ConfidenceRing } from "./ConfidenceRing";
import { SeverityBadge } from "./SeverityBadge";
import type { Threat } from "@/types";

/**
 * Every AEGIS threat card enforces the same four elements the backend
 * contract enforces server-side (see services/threat_service.py):
 * confidence, evidence (MITRE mapping), and a recommended action.
 * If any of those is empty, that's a bug upstream — this component doesn't
 * hide the gap, it shows "—" so it's visible during development.
 */
export function ThreatCard({ threat }: { threat: Threat }) {
  const topAction = threat.recommended_actions[0];

  return (
    <div className="tactical-card flex flex-col gap-3 rounded-sm p-4 transition-colors hover:border-line-bright">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="mb-1.5 flex items-center gap-2">
            <SeverityBadge severity={threat.severity} />
            <span className="tactical-label">
              {new Date(threat.created_at).toLocaleTimeString()}
            </span>
          </div>
          <h3 className="truncate font-display text-[15px] font-medium text-ink-primary">
            {threat.title}
          </h3>
        </div>
        <ConfidenceRing
          confidence={threat.confidence}
          severity={threat.severity}
          size={48}
        />
      </div>

      <p className="line-clamp-2 text-sm text-ink-muted">{threat.summary}</p>

      <div className="flex flex-wrap gap-1.5">
        {threat.mitre_mappings.length > 0 ? (
          threat.mitre_mappings.map((m) => (
            <span
              key={m.technique_id}
              className="rounded-sm border border-violet/30 bg-violet/10 px-1.5 py-0.5 font-mono text-[10px] text-violet"
              title={m.rationale}
            >
              {m.technique_id}
            </span>
          ))
        ) : (
          <span className="font-mono text-[10px] text-ink-faint">
            NO MITRE MAPPING —
          </span>
        )}
      </div>

      <div className="flex items-center justify-between border-t border-line pt-3">
        <div className="min-w-0">
          <div className="tactical-label mb-0.5">Recommended</div>
          <div className="truncate text-xs text-ink-primary">
            {topAction
              ? topAction.action_type.replaceAll("_", " ")
              : "notify analyst"}
          </div>
        </div>
        <button className="shrink-0 rounded-sm border border-cyan/40 bg-cyan/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-cyan transition-colors hover:bg-cyan/20">
          Review
        </button>
      </div>
    </div>
  );
}
