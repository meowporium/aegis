"use client";

import { useEffect, useState } from "react";
import { TopStatusBar } from "@/components/layout/TopStatusBar";
import { ThreatRadar } from "@/components/dashboard/ThreatRadar";
import { ThreatRow } from "@/components/dashboard/ThreatRow";
import { useLiveFeed } from "@/hooks/useLiveFeed";
import { api } from "@/lib/api";
import type { Threat } from "@/types";

export default function DashboardPage() {
  const { events, connected } = useLiveFeed();
  const [threats, setThreats] = useState<Threat[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    api
      .threats.list()
      .then((data) => setThreats(data as Threat[]))
      .catch(() => setLoadError(true))
      .finally(() => setLoading(false));
  }, []);

  // When the live feed announces a brand-new threat, refresh the list.
  useEffect(() => {
    if (events.some((e) => e.event_type === "threat.created")) {
      api
        .threats.list()
        .then((data) => setThreats(data as Threat[]))
        .catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [events.length]);

  const critical = threats.filter((t) => t.severity === "critical").length;
  const high = threats.filter((t) => t.severity === "high").length;
  const avgConfidence = threats.length
    ? Math.round(
        (threats.reduce((sum, t) => sum + t.confidence, 0) / threats.length) *
          100
      )
    : 0;

  // Posture calculations
  let postureColorClass = "bg-cyan";
  let postureHeadline = "SECURITY POSTURE NOMINAL";
  let postureDescription =
    "No active threats are currently registered. Sentinel is continuously ingesting telemetry, and behavioral baseline models are active.";

  if (critical > 0) {
    postureColorClass = "bg-signal";
    postureHeadline = "CRITICAL INCIDENT ACTIVE";
    postureDescription =
      "The AEGIS pipeline has detected one or more critical security threats requiring immediate analyst intervention. Automated containment playbooks are staged.";
  } else if (high > 0 || threats.length > 0) {
    postureColorClass = "bg-amber";
    postureHeadline = "ELEVATED ALERT LEVELS";
    postureDescription =
      "Active anomalies have been correlated against MITRE ATT&CK. Monitor the live attack graph and threat timeline for signs of lateral movement.";
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <TopStatusBar connected={connected} title="Dashboard" />

      <div className="flex-1 overflow-y-auto p-6">
        {/* Visual Thesis Header Moment */}
        <div className="mb-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Threat Radar Visual Signature */}
          <div className="tactical-card rounded-sm p-4 flex flex-col justify-between min-h-[280px]">
            <div>
              <h2 className="tactical-label mb-1">Threat Vectors</h2>
              <p className="text-[11px] text-ink-muted">MITRE ATT&CK tactic distribution</p>
            </div>
            <div className="flex-1 flex items-center justify-center">
              <ThreatRadar threats={threats} />
            </div>
          </div>

          {/* Posture Overview & Headline */}
          <div className="lg:col-span-2 tactical-card rounded-sm p-6 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span className={`h-2 w-2 rounded-full ${postureColorClass} animate-pulse`} />
                <span className="tactical-label">System Posture</span>
              </div>
              <h1 className="font-display text-2xl font-bold tracking-tight text-ink-primary mb-3">
                {postureHeadline}
              </h1>
              <p className="text-sm text-ink-muted leading-relaxed max-w-xl">
                {postureDescription}
              </p>
            </div>

            <div className="grid grid-cols-4 gap-4 mt-6 border-t border-line pt-5">
              <div>
                <div className="font-mono text-xl font-bold text-ink-primary">{threats.length}</div>
                <div className="tactical-label text-[9px] mt-0.5">Active Threats</div>
              </div>
              <div>
                <div className="font-mono text-xl font-bold text-ink-primary">{critical}</div>
                <div className="tactical-label text-[9px] mt-0.5">Critical</div>
              </div>
              <div>
                <div className="font-mono text-xl font-bold text-ink-primary">{avgConfidence}%</div>
                <div className="tactical-label text-[9px] mt-0.5">Avg Confidence</div>
              </div>
              <div>
                <div className="font-mono text-xl font-bold text-ink-primary">{events.length}</div>
                <div className="tactical-label text-[9px] mt-0.5">Events (Session)</div>
              </div>
            </div>
          </div>
        </div>

        <div className="mb-3 flex items-center justify-between">
          <h2 className="tactical-label">Threats requiring attention</h2>
        </div>

        {loading && (
          <div className="py-16 text-center text-sm text-ink-muted">
            Loading threat state…
          </div>
        )}

        {!loading && loadError && (
          <div className="tactical-card rounded-sm p-6 text-sm text-ink-muted">
            Couldn&apos;t reach the AEGIS backend at{" "}
            <code className="font-mono text-cyan">
              {process.env.NEXT_PUBLIC_API_BASE_URL ??
                "http://localhost:8000/api/v1"}
            </code>
            . Start the backend (see README) and this view will populate
            automatically — no mock data is shown in its place.
          </div>
        )}

        {!loading && !loadError && threats.length === 0 && (
          <div className="tactical-card rounded-sm p-6 text-sm text-ink-muted">
            No threats detected yet. Post a synthetic event to{" "}
            <code className="font-mono text-cyan">POST /api/v1/events</code>{" "}
            to exercise the full Sentinel → Oracle → Athena → Strategist →
            Commander pipeline.
          </div>
        )}

        {!loading && threats.length > 0 && (
          <div className="flex flex-col gap-3">
            {threats.map((t) => (
              <ThreatRow key={t.id} threat={t} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

