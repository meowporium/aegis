import { cn } from "@/lib/utils";
import type { Severity } from "@/types";

const STYLES: Record<Severity, string> = {
  info: "text-ink-muted border-line bg-surface",
  low: "text-cyan border-cyan/30 bg-cyan/10",
  medium: "text-amber border-amber/30 bg-amber/10",
  high: "text-amber border-amber/40 bg-amber/15",
  critical: "text-signal border-signal/40 bg-signal/10",
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-sm border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider",
        STYLES[severity]
      )}
    >
      <span
        className={cn(
          "h-1.5 w-1.5 rounded-full",
          severity === "critical" && "animate-blink"
        )}
        style={{ backgroundColor: "currentColor" }}
      />
      {severity}
    </span>
  );
}
