"use client";

import { TopStatusBar } from "@/components/layout/TopStatusBar";
import { useLiveFeed } from "@/hooks/useLiveFeed";

const EVENT_STYLES: Record<
  string,
  { label: string; color: string }
> = {
  "event.ingested": { label: "SENTINEL", color: "#8792A0" },
  "anomaly.detected": { label: "ORACLE", color: "#F5A623" },
  "threat.created": { label: "STRATEGIST", color: "#FF4757" },
  "agent.status": { label: "AGENT", color: "#4CE0D2" },
};

export default function ThreatFeedPage() {
  const { events, connected } = useLiveFeed();

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <TopStatusBar connected={connected} title="Threat Feed" />
      <div className="flex-1 overflow-y-auto p-6">
        {events.length === 0 && (
          <div className="tactical-card rounded-sm p-6 text-sm text-ink-muted">
            Listening on the live WebSocket feed — every Sentinel ingest,
            Oracle anomaly, and Strategist threat will stream in here as it
            happens, unfiltered.
          </div>
        )}

        <div className="space-y-1 font-mono text-xs">
          {events.map((e, i) => {
            const style = EVENT_STYLES[e.event_type] ?? {
              label: e.event_type.toUpperCase(),
              color: "#8792A0",
            };
            return (
              <div
                key={i}
                className="tactical-card flex items-center gap-3 rounded-sm px-3 py-2"
              >
                <span className="shrink-0 text-ink-faint">
                  {new Date(e.timestamp).toLocaleTimeString()}
                </span>
                <span
                  className="shrink-0 rounded-sm px-1.5 py-0.5 text-[10px] tracking-wider"
                  style={{ backgroundColor: `${style.color}1A`, color: style.color }}
                >
                  {style.label}
                </span>
                <span className="truncate text-ink-muted">
                  {JSON.stringify(e.data)}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
