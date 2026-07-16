"use client";

import { useCallback, useEffect, useState } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  type Edge,
  type Node,
  BackgroundVariant,
} from "reactflow";
import "reactflow/dist/style.css";
import { TopStatusBar } from "@/components/layout/TopStatusBar";
import { useLiveFeed } from "@/hooks/useLiveFeed";
import { api } from "@/lib/api";
import type { Threat } from "@/types";

const nodeBase: React.CSSProperties = {
  fontFamily: "var(--font-mono)",
  fontSize: 11,
  border: "1px solid #2A3644",
  borderRadius: 2,
  padding: "8px 12px",
  color: "#E8EDF2",
};

function threatToGraph(threats: Threat[]): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = [];
  const edges: Edge[] = [];
  const seenTechniques = new Set<string>();

  threats.forEach((t, i) => {
    const threatNodeId = `threat-${t.id}`;
    nodes.push({
      id: threatNodeId,
      position: { x: 0, y: i * 140 },
      data: { label: t.title },
      style: {
        ...nodeBase,
        background: "#151C27",
        borderColor:
          t.severity === "critical" ? "#8C2530" : "#2A3644",
        width: 220,
      },
    });

    t.mitre_mappings.forEach((m, j) => {
      if (!seenTechniques.has(m.technique_id)) {
        seenTechniques.add(m.technique_id);
        nodes.push({
          id: `technique-${m.technique_id}`,
          position: { x: 320, y: (nodes.length - 1) * 90 },
          data: { label: m.technique_id },
          style: { ...nodeBase, background: "#151C27", borderColor: "#4F4877", width: 140 },
        });
      }
      edges.push({
        id: `${threatNodeId}-${m.technique_id}-${j}`,
        source: threatNodeId,
        target: `technique-${m.technique_id}`,
        label: `${Math.round(m.match_confidence * 100)}%`,
        style: { stroke: "#4F4877" },
        labelStyle: { fill: "#8792A0", fontFamily: "var(--font-mono)", fontSize: 10 },
      });
    });

    t.predicted_next_steps.forEach((p, k) => {
      const predictedId = `predicted-${p.technique_id}-${t.id}`;
      nodes.push({
        id: predictedId,
        position: { x: 620, y: (i * 2 + k) * 90 },
        data: { label: `${p.technique_id} (predicted)` },
        style: {
          ...nodeBase,
          background: "transparent",
          borderColor: "#8F6316",
          borderStyle: "dashed",
          width: 160,
          color: "#F5A623",
        },
      });
      edges.push({
        id: `${threatNodeId}-predicted-${p.technique_id}`,
        source: threatNodeId,
        target: predictedId,
        animated: true,
        style: { stroke: "#8F6316" },
      });
    });
  });

  return { nodes, edges };
}

export default function AttackGraphPage() {
  const { connected } = useLiveFeed();
  const [nodes, setNodes] = useState<Node[]>([]);
  const [edges, setEdges] = useState<Edge[]>([]);
  const [empty, setEmpty] = useState(false);

  const load = useCallback(() => {
    api
      .threats.list()
      .then((data) => {
        const threats = data as Threat[];
        if (threats.length === 0) {
          setEmpty(true);
          return;
        }
        const { nodes, edges } = threatToGraph(threats);
        setNodes(nodes);
        setEdges(edges);
      })
      .catch(() => setEmpty(true));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <TopStatusBar connected={connected} title="Attack Graph" />
      <div className="relative flex-1">
        {empty && (
          <div className="absolute inset-0 z-10 flex items-center justify-center">
            <div className="tactical-card max-w-sm rounded-sm p-6 text-center text-sm text-ink-muted">
              No attack graph data yet. This view renders Threat → MITRE
              technique → predicted-next-step relationships pulled from
              Neo4j once Strategist has processed at least one threat.
            </div>
          </div>
        )}
        <ReactFlow
          nodes={nodes}
          edges={edges}
          fitView
          proOptions={{ hideAttribution: true }}
        >
          <Background
            variant={BackgroundVariant.Dots}
            gap={24}
            size={1}
            color="#1E2733"
          />
          <Controls className="!border !border-line !bg-surface [&_button]:!border-line [&_button]:!bg-surface [&_button]:!fill-ink-muted" />
          <MiniMap
            style={{ background: "#10161F" }}
            maskColor="rgba(10,14,20,0.7)"
            nodeColor="#2A3644"
          />
        </ReactFlow>
      </div>
    </div>
  );
}
