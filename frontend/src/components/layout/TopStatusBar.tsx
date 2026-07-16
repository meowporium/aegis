"use client";

import { cn } from "@/lib/utils";
import type { AgentName } from "@/types";

const AGENT_ORDER: { name: AgentName; label: string }[] = [
  { name: "sentinel", label: "Sentinel" },
  { name: "oracle", label: "Oracle" },
  { name: "athena", label: "Athena" },
  { name: "strategist", label: "Strategist" },
  { name: "commander", label: "Commander" },
];

interface TopStatusBarProps {
  connected: boolean;
  title: string;
}

export function TopStatusBar({ connected, title }: TopStatusBarProps) {
  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-line bg-surface/60 px-6 backdrop-blur">
      <h1 className="font-display text-sm font-medium tracking-wide text-ink-primary">
        {title}
      </h1>

      <div className="flex items-center gap-5">
        <div className="flex items-center gap-3">
          {AGENT_ORDER.map((a) => (
            <div key={a.name} className="group relative flex items-center gap-1.5">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inline-flex h-full w-full animate-pulse_ring rounded-full bg-cyan" />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-cyan" />
              </span>
              <span className="font-mono text-[10px] uppercase tracking-wider text-ink-faint group-hover:text-ink-muted">
                {a.label}
              </span>
            </div>
          ))}
        </div>

        <div className="flex items-center gap-2 border-l border-line pl-5">
          <span
            className={cn(
              "h-1.5 w-1.5 rounded-full",
              connected ? "bg-cyan" : "bg-signal"
            )}
          />
          <span className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
            {connected ? "Live feed connected" : "Reconnecting…"}
          </span>
        </div>
      </div>
    </header>
  );
}
