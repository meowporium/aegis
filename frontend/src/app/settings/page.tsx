"use client";

import { useEffect, useState } from "react";
import { TopStatusBar } from "@/components/layout/TopStatusBar";
import { useLiveFeed } from "@/hooks/useLiveFeed";
import { api } from "@/lib/api";
import type { AgentStatus } from "@/types";

const SERVICES = [
  { name: "PostgreSQL", role: "Events, threats, actions (system of record)" },
  { name: "Neo4j", role: "Attack graph & technique relationships" },
  { name: "Qdrant", role: "MITRE/CVE/NIST/CERT vector search (Athena)" },
  { name: "Redis", role: "Live event bus & agent pub/sub" },
  { name: "Ollama", role: "Local LLM inference (Commander narration)" },
];

export default function SettingsPage() {
  const { connected } = useLiveFeed();
  const [agents, setAgents] = useState<AgentStatus[]>([]);

  useEffect(() => {
    api
      .agents.status()
      .then((data) => setAgents(data as AgentStatus[]))
      .catch(() => {});
  }, []);

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <TopStatusBar connected={connected} title="Settings" />
      <div className="flex-1 overflow-y-auto p-6">
        <section className="mb-8">
          <h2 className="tactical-label mb-3">Agent Roster</h2>
          <div className="tactical-card divide-y divide-line rounded-sm">
            {agents.map((a) => (
              <div
                key={a.agent}
                className="flex items-center justify-between px-4 py-3"
              >
                <div>
                  <div className="font-display text-sm capitalize text-ink-primary">
                    {a.agent}
                  </div>
                  <div className="text-xs text-ink-muted">{a.detail}</div>
                </div>
                <span
                  className={`rounded-sm border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider ${
                    a.status === "not_implemented"
                      ? "border-line text-ink-faint"
                      : "border-cyan/30 bg-cyan/10 text-cyan"
                  }`}
                >
                  {a.status === "not_implemented" ? "Future agent" : a.status}
                </span>
              </div>
            ))}
          </div>
        </section>

        <section>
          <h2 className="tactical-label mb-3">Connected Services</h2>
          <div className="tactical-card divide-y divide-line rounded-sm">
            {SERVICES.map((s) => (
              <div key={s.name} className="flex items-center justify-between px-4 py-3">
                <div>
                  <div className="font-display text-sm text-ink-primary">
                    {s.name}
                  </div>
                  <div className="text-xs text-ink-muted">{s.role}</div>
                </div>
                <span className="h-1.5 w-1.5 rounded-full bg-cyan" />
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
