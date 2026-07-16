import { cn } from "@/lib/utils";
import type { Severity } from "@/types";

const SEVERITY_COLOR: Record<Severity, string> = {
  info: "#4A5461",
  low: "#4CE0D2",
  medium: "#F5A623",
  high: "#F5A623",
  critical: "#FF4757",
};

interface ConfidenceRingProps {
  /** 0-1 */
  confidence: number;
  severity: Severity;
  size?: number;
  label?: string;
}

/**
 * Renders confidence as a partial ring, like a radar sweep frozen mid-scan —
 * the recurring visual grammar that ties every threat card, host card, and
 * chat citation back to "how sure is AEGIS, and does that match the risk."
 */
export function ConfidenceRing({
  confidence,
  severity,
  size = 56,
  label,
}: ConfidenceRingProps) {
  const stroke = 4;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - confidence);
  const color = SEVERITY_COLOR[severity];

  return (
    <div className="relative inline-flex flex-col items-center justify-center">
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#1E2733"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{
            transition: "stroke-dashoffset 700ms cubic-bezier(0.2,0.6,0.4,1)",
          }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span
          className="font-mono font-semibold leading-none"
          style={{ fontSize: size * 0.26, color }}
        >
          {Math.round(confidence * 100)}
        </span>
      </div>
      {label && (
        <span className={cn("tactical-label mt-1")}>{label}</span>
      )}
    </div>
  );
}
