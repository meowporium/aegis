"use client";

import { ConfidenceRing } from "./ConfidenceRing";
import { SeverityBadge } from "./SeverityBadge";
import type { Threat } from "@/types";

interface ThreatRowProps {
  threat: Threat;
}

export function ThreatRow({ threat }: ThreatRowProps) {
  const topAction = threat.recommended_actions[0];

  return (
    <div className="tactical-card flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-sm p-4 transition-colors hover:border-line-bright">
      {/* Left: Severity badge, time, and title/summary */}
      <div className="flex flex-1 items-start gap-4 min-w-0">
        <div className="flex flex-col gap-1.5 shrink-0 items-start">
          <SeverityBadge severity={threat.severity} />
          <span className="tactical-label text-[9px] font-mono leading-none">
            {new Date(threat.created_at).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            })}
          </span>
        </div>

        <div className="min-w-0 flex-1">
          <h3 className="truncate font-display text-sm font-medium text-ink-primary">
            {threat.title}
          </h3>
          <p className="mt-1 line-clamp-1 text-xs text-ink-muted">
            {threat.summary}
          </p>
        </div>
      </div>

      {/* Right: MITRE chips, Confidence Ring, recommended actions, and review action button */}
      <div className="flex items-center justify-between md:justify-end gap-6 shrink-0 border-t border-line md:border-0 pt-3 md:pt-0">
        <div className="flex flex-wrap gap-1.5 max-w-[150px]">
          {threat.mitre_mappings.length > 0 ? (
            threat.mitre_mappings.slice(0, 2).map((m) => (
              <span
                key={m.technique_id}
                className="rounded-sm border border-violet/30 bg-violet/10 px-1.5 py-0.5 font-mono text-[9px] text-violet"
                title={m.rationale}
              >
                {m.technique_id}
              </span>
            ))
          ) : (
            <span className="font-mono text-[9px] text-ink-faint">
              NO MITRE
            </span>
          )}
          {threat.mitre_mappings.length > 2 && (
            <span className="font-mono text-[9px] text-ink-faint px-1.5 py-0.5">
              +{threat.mitre_mappings.length - 2}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <ConfidenceRing
            confidence={threat.confidence}
            severity={threat.severity}
            size={36}
          />
          <div className="text-left hidden sm:block">
            <div className="tactical-label text-[8px] leading-none mb-0.5">RECOMMENDED</div>
            <div className="truncate text-xs text-ink-primary max-w-[120px] font-mono">
              {topAction
                ? topAction.action_type.replaceAll("_", " ")
                : "notify analyst"}
            </div>
          </div>
        </div>

        <button className="shrink-0 rounded-sm border border-cyan/40 bg-cyan/10 px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-cyan transition-colors hover:bg-cyan/20">
          Review
        </button>
      </div>
    </div>
  );
}
