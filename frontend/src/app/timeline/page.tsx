"use client";

import { useEffect, useState } from "react";
import { TopStatusBar } from "@/components/layout/TopStatusBar";
import { ThreatRow } from "@/components/dashboard/ThreatRow";
import { useLiveFeed } from "@/hooks/useLiveFeed";
import { api } from "@/lib/api";
import type { Threat } from "@/types";

export default function TimelinePage() {
  const { connected } = useLiveFeed();
  const [threats, setThreats] = useState<Threat[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .threats.list()
      .then((data) => setThreats(data as Threat[]))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const sorted = [...threats].sort(
    (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
  );

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <TopStatusBar connected={connected} title="Threat Timeline" />
      <div className="flex-1 overflow-y-auto p-6">
        {loading && (
          <div className="py-16 text-center text-sm text-ink-muted">
            Loading timeline…
          </div>
        )}

        {!loading && sorted.length === 0 && (
          <div className="tactical-card rounded-sm p-6 text-sm text-ink-muted">
            No threats yet — the timeline populates as Strategist synthesizes
            anomalies into threats.
          </div>
        )}

        {!loading && sorted.length > 0 && (
          <div className="relative ml-3 border-l border-line pl-8">
            {sorted.map((t) => (
              <div key={t.id} className="relative mb-4 last:mb-0">
                {/* Timeline Dot Indicator */}
                <span
                  className="absolute -left-[38px] top-5 h-3 w-3 rounded-full border-2 border-void"
                  style={{
                    backgroundColor:
                      t.severity === "critical"
                        ? "#FF4757"
                        : t.severity === "high" || t.severity === "medium"
                        ? "#F5A623"
                        : "#4CE0D2",
                  }}
                />
                <ThreatRow threat={t} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

