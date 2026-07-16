"use client";

import { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from "recharts";
import type { Threat } from "@/types";

interface ThreatRadarProps {
  threats: Threat[];
}

export function ThreatRadar({ threats }: ThreatRadarProps) {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-surface/50 font-mono text-xs text-ink-faint">
        INITIALIZING RADAR SYSTEM...
      </div>
    );
  }

  // Define vector categories
  let access = 0;
  let execution = 0;
  let evasion = 0;
  let movement = 0;
  let impact = 0;

  threats.forEach((t) => {
    if (t.mitre_mappings && t.mitre_mappings.length > 0) {
      t.mitre_mappings.forEach((m) => {
        const id = m.technique_id.toUpperCase();
        if (id.startsWith("T1078") || id.startsWith("T1110") || id.startsWith("T1003")) {
          access += 1;
        } else if (id.startsWith("T1059") || id.startsWith("T1204") || id.startsWith("T1053")) {
          execution += 1;
        } else if (
          id.startsWith("T1027") ||
          id.startsWith("T1036") ||
          id.startsWith("T1055") ||
          id.startsWith("T1068")
        ) {
          evasion += 1;
        } else if (
          id.startsWith("T1021") ||
          id.startsWith("T1090") ||
          id.startsWith("T1046") ||
          id.startsWith("T1016") ||
          id.startsWith("T1018")
        ) {
          movement += 1;
        } else if (
          id.startsWith("T1071") ||
          id.startsWith("T1041") ||
          id.startsWith("T1486") ||
          id.startsWith("T1489")
        ) {
          impact += 1;
        } else {
          // Heuristic fallback
          if (t.severity === "critical") impact += 1;
          else if (t.severity === "high") evasion += 1;
          else if (t.severity === "medium") execution += 1;
          else access += 1;
        }
      });
    } else {
      if (t.severity === "critical") impact += 1;
      else if (t.severity === "high") evasion += 1;
      else if (t.severity === "medium") execution += 1;
      else access += 1;
    }
  });

  const maxVal = Math.max(access, execution, evasion, movement, impact, 1);

  const data = [
    { subject: "ACCESS", value: access },
    { subject: "EXECUTION", value: execution },
    { subject: "EVASION", value: evasion },
    { subject: "MOVEMENT", value: movement },
    { subject: "IMPACT", value: impact },
  ];

  // Dynamic colors based on threat severity
  const hasCritical = threats.some((t) => t.severity === "critical");
  const hasHigh = threats.some((t) => t.severity === "high");

  let themeColor = "#4CE0D2"; // cyan (nominal)
  if (hasCritical) {
    themeColor = "#FF4757"; // signal/red
  } else if (hasHigh) {
    themeColor = "#F5A623"; // amber
  }

  return (
    <div className="h-full w-full min-h-[220px]">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart cx="50%" cy="50%" outerRadius="75%" data={data}>
          <PolarGrid stroke="#1E2733" />
          <PolarAngleAxis
            dataKey="subject"
            tick={{
              fill: "#8792A0",
              fontSize: 9,
              fontFamily: "var(--font-mono)",
              letterSpacing: "0.08em",
            }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, maxVal]}
            tick={false}
            axisLine={false}
          />
          <Radar
            name="Threats"
            dataKey="value"
            stroke={themeColor}
            fill={themeColor}
            fillOpacity={0.2}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
