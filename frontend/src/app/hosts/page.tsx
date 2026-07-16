"use client";

import { useEffect, useState } from "react";
import { Lock, Unlock, ArrowUpDown } from "lucide-react";
import { TopStatusBar } from "@/components/layout/TopStatusBar";
import { useLiveFeed } from "@/hooks/useLiveFeed";
import { api } from "@/lib/api";
import type { Host } from "@/types";

function riskColor(score: number) {
  if (score >= 80) return "#FF4757"; // signal/red
  if (score >= 50) return "#F5A623"; // amber
  return "#4CE0D2"; // cyan
}

type SortField = "hostname" | "risk_score" | "criticality";

export default function HostExplorerPage() {
  const { connected } = useLiveFeed();
  const [hosts, setHosts] = useState<Host[]>([]);
  const [loading, setLoading] = useState(true);
  const [sortBy, setSortBy] = useState<SortField>("risk_score");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");

  useEffect(() => {
    api
      .hosts.list()
      .then((data) => setHosts(data as Host[]))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSort = (field: SortField) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc");
    } else {
      setSortBy(field);
      setSortOrder("desc");
    }
  };

  const sortedHosts = [...hosts].sort((a, b) => {
    let valA = a[sortBy];
    let valB = b[sortBy];

    if (typeof valA === "string") {
      valA = valA.toLowerCase();
      valB = (valB as string).toLowerCase();
    }

    if (valA < valB) return sortOrder === "asc" ? -1 : 1;
    if (valA > valB) return sortOrder === "asc" ? 1 : -1;
    return 0;
  });

  // Dynamic posture overview
  const isolatedCount = hosts.filter((h) => h.is_isolated).length;
  const highRiskCount = hosts.filter((h) => h.risk_score >= 80).length;
  const mediumRiskCount = hosts.filter((h) => h.risk_score >= 50 && h.risk_score < 80).length;

  let hostStatusColorClass = "bg-cyan";
  let hostStatusHeadline = "ALL SYSTEM ENDPOINTS NOMINAL";
  let hostStatusDescription =
    "All monitored endpoints are connected and reporting normal behavioral baselines. No network containment actions are currently requested.";

  if (isolatedCount > 0) {
    hostStatusColorClass = "bg-signal";
    hostStatusHeadline = "CRITICAL SECTOR CONTAINMENT ACTIVE";
    hostStatusDescription = `${isolatedCount} system endpoint(s) have been isolated from the local network to contain active anomalies. Inspect logs before reconnecting.`;
  } else if (highRiskCount > 0) {
    hostStatusColorClass = "bg-signal";
    hostStatusHeadline = "INVENTORY RISK LEVEL ELEVATED";
    hostStatusDescription = `${highRiskCount} host(s) show severe anomaly scores mapping to MITRE techniques. Isolation playbooks have been prepared.`;
  } else if (mediumRiskCount > 0) {
    hostStatusColorClass = "bg-amber";
    hostStatusHeadline = "ACTIVE ANOMALY SUSPICION ACTIVE";
    hostStatusDescription = `Behavioral baseline adjustments are running. ${mediumRiskCount} host(s) are in monitoring state.`;
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <TopStatusBar connected={connected} title="Host Explorer" />
      <div className="flex-1 overflow-y-auto p-6">
        {loading && (
          <div className="py-16 text-center text-sm text-ink-muted">
            Loading host inventory…
          </div>
        )}

        {!loading && hosts.length === 0 && (
          <div className="tactical-card rounded-sm p-6 text-sm text-ink-muted">
            No hosts registered yet. Hosts are created automatically the
            first time Sentinel observes telemetry referencing a new
            hostname.
          </div>
        )}

        {!loading && hosts.length > 0 && (
          <>
            {/* Visual Thesis Header Moment */}
            <div className="tactical-card rounded-sm p-6 mb-6">
              <div className="flex items-center gap-2 mb-2">
                <span className={`h-2 w-2 rounded-full ${hostStatusColorClass} animate-pulse`} />
                <span className="tactical-label">Inventory Posture</span>
              </div>
              <h1 className="font-display text-2xl font-bold tracking-tight text-ink-primary mb-3">
                {hostStatusHeadline}
              </h1>
              <p className="text-sm text-ink-muted leading-relaxed max-w-2xl">
                {hostStatusDescription}
              </p>
            </div>

            <div className="tactical-card overflow-hidden rounded-sm">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-line bg-surface-raised">
                    <th
                      className="tactical-label px-4 py-3 font-normal cursor-pointer hover:text-ink-primary select-none transition-colors"
                      onClick={() => handleSort("hostname")}
                    >
                      <span className="flex items-center gap-1">
                        Hostname
                        <ArrowUpDown className="h-3 w-3 opacity-60" />
                        {sortBy === "hostname" && (sortOrder === "asc" ? "▲" : "▼")}
                      </span>
                    </th>
                    <th className="tactical-label px-4 py-3 font-normal">IP</th>
                    <th className="tactical-label px-4 py-3 font-normal">Platform</th>
                    <th
                      className="tactical-label px-4 py-3 font-normal cursor-pointer hover:text-ink-primary select-none transition-colors"
                      onClick={() => handleSort("criticality")}
                    >
                      <span className="flex items-center gap-1">
                        Criticality
                        <ArrowUpDown className="h-3 w-3 opacity-60" />
                        {sortBy === "criticality" && (sortOrder === "asc" ? "▲" : "▼")}
                      </span>
                    </th>
                    <th
                      className="tactical-label px-4 py-3 font-normal cursor-pointer hover:text-ink-primary select-none transition-colors"
                      onClick={() => handleSort("risk_score")}
                    >
                      <span className="flex items-center gap-1">
                        Risk Score
                        <ArrowUpDown className="h-3 w-3 opacity-60" />
                        {sortBy === "risk_score" && (sortOrder === "asc" ? "▲" : "▼")}
                      </span>
                    </th>
                    <th className="tactical-label px-4 py-3 font-normal">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {sortedHosts.map((h) => (
                    <tr
                      key={h.id}
                      className="border-b border-line last:border-0 hover:bg-surface-raised/50"
                    >
                      <td className="px-4 py-3 font-mono text-ink-primary">
                        {h.hostname}
                      </td>
                      <td className="px-4 py-3 font-mono text-ink-muted">
                        {h.ip_address ?? "—"}
                      </td>
                      <td className="px-4 py-3 text-ink-muted">
                        {h.os_platform ?? "unknown"}
                      </td>
                      <td className="px-4 py-3 text-ink-muted capitalize">
                        {h.criticality}
                      </td>
                      <td className="px-4 py-3">
                        {/* Risk Bar Column */}
                        <div className="flex items-center gap-3">
                          <div className="relative h-2 w-24 rounded-sm bg-line overflow-hidden shrink-0">
                            <div
                              className="h-full rounded-sm transition-all duration-500"
                              style={{
                                width: `${h.risk_score}%`,
                                backgroundColor: riskColor(h.risk_score),
                              }}
                            />
                          </div>
                          <span
                            className="font-mono text-xs font-semibold w-8 text-right shrink-0"
                            style={{ color: riskColor(h.risk_score) }}
                          >
                            {Math.round(h.risk_score)}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        {h.is_isolated ? (
                          <span className="flex items-center gap-1.5 text-signal font-mono text-xs">
                            <Lock className="h-3.5 w-3.5" /> Isolated
                          </span>
                        ) : (
                          <span className="flex items-center gap-1.5 text-ink-muted font-mono text-xs">
                            <Unlock className="h-3.5 w-3.5" /> Connected
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

