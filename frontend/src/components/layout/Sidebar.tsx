"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutGrid,
  Activity,
  Share2,
  MessageSquareText,
  Server,
  Rss,
  Settings,
  ShieldHalf,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutGrid },
  { href: "/timeline", label: "Threat Timeline", icon: Activity },
  { href: "/attack-graph", label: "Attack Graph", icon: Share2 },
  { href: "/commander", label: "AI Commander", icon: MessageSquareText },
  { href: "/hosts", label: "Host Explorer", icon: Server },
  { href: "/threat-feed", label: "Threat Feed", icon: Rss },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex h-screen w-16 lg:w-60 shrink-0 flex-col border-r border-line bg-surface transition-all duration-300">
      <div className="flex items-center justify-center lg:justify-start gap-2.5 border-b border-line px-4 lg:px-5 py-5">
        <ShieldHalf className="h-6 w-6 text-cyan shrink-0" strokeWidth={1.75} />
        <div className="hidden lg:block">
          <div className="font-display text-sm font-semibold tracking-wide text-ink-primary">
            AEGIS
          </div>
          <div className="tactical-label leading-none">Cyber Commander</div>
        </div>
      </div>

      <nav className="flex flex-1 flex-col gap-0.5 p-2 lg:p-3">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center justify-center lg:justify-start gap-3 rounded-sm p-2.5 lg:px-3 lg:py-2.5 text-sm transition-colors",
                active
                  ? "border-l-2 border-cyan bg-cyan/10 text-cyan"
                  : "border-l-2 border-transparent text-ink-muted hover:bg-surface-raised hover:text-ink-primary"
              )}
              title={label}
            >
              <Icon className="h-4 w-4 shrink-0" strokeWidth={1.75} />
              <span className="hidden lg:block">{label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-line p-4">
        <div className="hidden lg:block">
          <div className="tactical-label mb-1">System</div>
          <div className="flex items-center gap-2 text-xs text-ink-muted">
            <span className="h-1.5 w-1.5 rounded-full bg-cyan" />
            All agents nominal
          </div>
        </div>
        <div className="block lg:hidden flex justify-center">
          <span className="h-2 w-2 rounded-full bg-cyan animate-pulse animate-duration-1000" title="All agents nominal" />
        </div>
      </div>
    </aside>
  );
}

