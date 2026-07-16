"use client";

import { useEffect, useRef } from "react";

function AttackGraphIllustration() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx2d = canvas.getContext("2d");
    if (!ctx2d) return;
    const ctx = ctx2d as CanvasRenderingContext2D;

    const W = canvas.width;
    const H = canvas.height;

    type Node = {
      x: number;
      y: number;
      label: string;
      compromised: boolean;
      highlighted: boolean;
      r: number;
    };

    const nodes: Node[] = [
      { x: 80,  y: 80,  label: "phish",    compromised: false, highlighted: false, r: 14 },
      { x: 200, y: 55,  label: "cred",     compromised: false, highlighted: false, r: 14 },
      { x: 310, y: 90,  label: "lsass",    compromised: true,  highlighted: true,  r: 18 },
      { x: 160, y: 180, label: "lateral",  compromised: false, highlighted: false, r: 14 },
      { x: 270, y: 200, label: "dc",       compromised: false, highlighted: false, r: 14 },
      { x: 400, y: 160, label: "exfil",    compromised: false, highlighted: false, r: 14 },
      { x: 90,  y: 260, label: "host-a",   compromised: false, highlighted: false, r: 12 },
      { x: 220, y: 290, label: "host-b",   compromised: false, highlighted: false, r: 12 },
      { x: 370, y: 280, label: "c2",       compromised: false, highlighted: false, r: 14 },
      { x: 450, y: 80,  label: "pivot",    compromised: false, highlighted: false, r: 12 },
    ];

    const edges: [number, number][] = [
      [0, 1], [1, 2], [1, 3], [2, 4], [2, 5],
      [3, 6], [3, 7], [4, 7], [5, 8], [5, 9],
      [7, 8], [2, 9],
    ];

    function stippleFill(
      x: number, y: number, r: number,
      color: string, density: number
    ) {
      ctx.fillStyle = color;
      const area = Math.PI * r * r;
      const count = Math.floor(area * density);
      for (let i = 0; i < count; i++) {
        const angle = Math.random() * 2 * Math.PI;
        const dist = Math.sqrt(Math.random()) * r;
        ctx.beginPath();
        ctx.arc(x + Math.cos(angle) * dist, y + Math.sin(angle) * dist, 0.8, 0, 2 * Math.PI);
        ctx.fill();
      }
    }

    function draw() {
      ctx.clearRect(0, 0, W, H);

      ctx.fillStyle = "rgba(20,23,26,0.03)";
      for (let i = 0; i < 600; i++) {
        ctx.beginPath();
        ctx.arc(Math.random() * W, Math.random() * H, 0.6, 0, 2 * Math.PI);
        ctx.fill();
      }

      edges.forEach(([a, b]) => {
        const na = nodes[a], nb = nodes[b];
        const isHot = na.compromised || nb.compromised;
        ctx.beginPath();
        ctx.moveTo(na.x, na.y);
        ctx.lineTo(nb.x, nb.y);
        ctx.strokeStyle = isHot ? "rgba(255,71,87,0.45)" : "rgba(20,23,26,0.18)";
        ctx.lineWidth = isHot ? 1.5 : 0.8;
        if (!isHot) {
          ctx.setLineDash([3, 4]);
        } else {
          ctx.setLineDash([]);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      });

      nodes.forEach((n) => {
        if (n.highlighted) {
          stippleFill(n.x, n.y, n.r + 14, "rgba(255,71,87,0.07)", 0.04);
        }

        ctx.beginPath();
        ctx.arc(n.x, n.y, n.r, 0, 2 * Math.PI);
        if (n.highlighted) {
          ctx.fillStyle = "#FF4757";
        } else if (n.compromised) {
          ctx.fillStyle = "rgba(255,71,87,0.2)";
        } else {
          ctx.fillStyle = "#FAF9F6";
        }
        ctx.fill();

        ctx.strokeStyle = n.highlighted ? "#FF4757" : n.compromised ? "rgba(255,71,87,0.6)" : "rgba(20,23,26,0.35)";
        ctx.lineWidth = n.highlighted ? 2 : 1;
        ctx.stroke();

        stippleFill(n.x, n.y, n.r - 2,
          n.highlighted ? "rgba(20,23,26,0.18)" : "rgba(20,23,26,0.06)", 0.06);

        ctx.font = `500 8px 'JetBrains Mono', monospace`;
        ctx.fillStyle = n.highlighted ? "#FAF9F6" : "rgba(20,23,26,0.6)";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(n.label.toUpperCase(), n.x, n.y);
      });

      ctx.font = `500 9px 'JetBrains Mono', monospace`;
      ctx.fillStyle = "rgba(20,23,26,0.38)";
      ctx.textAlign = "left";
      ctx.fillText("ATTACK GRAPH · T1003.001 FLAGGED", 12, H - 12);
    }

    draw();
  }, []);

  return (
    <canvas
      ref={canvasRef}
      width={500}
      height={320}
      style={{ width: "100%", maxWidth: 500, height: "auto" }}
      aria-label="AEGIS attack graph illustration showing a kill chain with the LSASS credential dumping node highlighted in signal-red"
    />
  );
}

function Nav() {
  return (
    <nav
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        padding: "20px 48px",
        borderBottom: "1px solid rgba(20,23,26,0.08)",
        position: "sticky",
        top: 0,
        background: "rgba(250,249,246,0.92)",
        backdropFilter: "blur(12px)",
        zIndex: 50,
      }}
    >
      <span
        style={{
          fontFamily: "var(--font-display), sans-serif",
          fontWeight: 700,
          fontSize: 22,
          letterSpacing: "-0.04em",
          color: "#14171A",
        }}
      >
        AEGIS
      </span>

      <div style={{ display: "flex", alignItems: "center", gap: 36 }}>
        {["PLATFORM", "HOW IT WORKS", "GITHUB"].map((label) => (
          <a
            key={label}
            href={label === "GITHUB" ? "https://github.com/meowporium" : `#${label.toLowerCase().replaceAll(" ", "-")}`}
            style={{
              fontFamily: "var(--font-mono), monospace",
              fontSize: 10,
              fontWeight: 600,
              letterSpacing: "0.18em",
              textTransform: "uppercase",
              color: "rgba(20,23,26,0.55)",
              textDecoration: "none",
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) => (e.currentTarget.style.color = "#14171A")}
            onMouseLeave={(e) => (e.currentTarget.style.color = "rgba(20,23,26,0.55)")}
          >
            {label}
          </a>
        ))}

        <a
          href="/"
          id="nav-get-started"
          style={{
            fontFamily: "var(--font-mono), monospace",
            fontSize: 10,
            fontWeight: 600,
            letterSpacing: "0.14em",
            textTransform: "uppercase",
            color: "#FAF9F6",
            background: "#14171A",
            padding: "9px 20px",
            borderRadius: 999,
            textDecoration: "none",
            transition: "background 0.15s, transform 0.15s",
            display: "inline-block",
          }}
          onMouseEnter={(e) => {
            (e.currentTarget as HTMLAnchorElement).style.background = "#FF4757";
            (e.currentTarget as HTMLAnchorElement).style.transform = "translateY(-1px)";
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLAnchorElement).style.background = "#14171A";
            (e.currentTarget as HTMLAnchorElement).style.transform = "translateY(0)";
          }}
        >
          GET STARTED
        </a>
      </div>
    </nav>
  );
}

function Hero() {
  return (
    <section
      id="platform"
      style={{
        display: "grid",
        gridTemplateColumns: "1fr 1fr",
        gap: "48px 80px",
        alignItems: "center",
        maxWidth: 1200,
        margin: "0 auto",
        padding: "96px 48px 80px",
      }}
    >
      <div>
        <p
          style={{
            fontFamily: "var(--font-mono), monospace",
            fontSize: 10,
            fontWeight: 600,
            letterSpacing: "0.2em",
            textTransform: "uppercase",
            color: "#FF4757",
            marginBottom: 24,
          }}
        >
          Autonomous AI Cyber-Defense
        </p>

        <h1
          style={{
            fontFamily: "var(--font-display), sans-serif",
            fontWeight: 700,
            fontSize: "clamp(44px, 5.5vw, 68px)",
            lineHeight: 1.04,
            letterSpacing: "-0.04em",
            color: "#14171A",
            margin: "0 0 24px",
          }}
        >
          The AI&nbsp;Commander
          <br />
          for Cyber&nbsp;Defense.
        </h1>

        <p
          style={{
            fontFamily: "var(--font-body), sans-serif",
            fontSize: 18,
            lineHeight: 1.65,
            color: "rgba(20,23,26,0.62)",
            maxWidth: 460,
            margin: "0 0 40px",
          }}
        >
          AEGIS continuously ingests security telemetry, detects behavioral
          anomalies, predicts attacker intent against MITRE ATT&amp;CK, and
          recommends containment actions — with a human approving every move.
        </p>

        <div style={{ display: "flex", alignItems: "center", gap: 24, flexWrap: "wrap" }}>
          <a
            id="hero-open-dashboard"
            href="/"
            style={{
              fontFamily: "var(--font-mono), monospace",
              fontSize: 11,
              fontWeight: 600,
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              color: "#FAF9F6",
              background: "#14171A",
              padding: "14px 28px",
              borderRadius: 999,
              textDecoration: "none",
              transition: "background 0.15s, transform 0.15s",
              display: "inline-block",
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLAnchorElement).style.background = "#FF4757";
              (e.currentTarget as HTMLAnchorElement).style.transform = "translateY(-1px)";
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLAnchorElement).style.background = "#14171A";
              (e.currentTarget as HTMLAnchorElement).style.transform = "translateY(0)";
            }}
          >
            Open Dashboard
          </a>

          <a
            id="hero-see-it-work"
            href="#how-it-works"
            style={{
              fontFamily: "var(--font-body), sans-serif",
              fontSize: 14,
              fontWeight: 500,
              color: "rgba(20,23,26,0.6)",
              textDecoration: "none",
              display: "flex",
              alignItems: "center",
              gap: 6,
              transition: "color 0.15s",
            }}
            onMouseEnter={(e) => (e.currentTarget.style.color = "#14171A")}
            onMouseLeave={(e) => (e.currentTarget.style.color = "rgba(20,23,26,0.6)")}
          >
            See it work
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M2 7h10M7 2l5 5-5 5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </a>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          background: "rgba(20,23,26,0.03)",
          border: "1px solid rgba(20,23,26,0.08)",
          borderRadius: 12,
          padding: "32px 24px",
        }}
      >
        <AttackGraphIllustration />
      </div>
    </section>
  );
}

type AgentDef = { name: string; role: string; desc: string };

const AGENTS: AgentDef[] = [
  {
    name: "Sentinel",
    role: "collect / normalize",
    desc: "Ingests raw security telemetry from any source and normalises it into a structured event model the pipeline can reason over.",
  },
  {
    name: "Oracle",
    role: "anomaly scoring",
    desc: "Scores each event with an Isolation Forest trained on a rolling per-entity feature window. Forwards anomalous events downstream; drops the rest.",
  },
  {
    name: "Athena",
    role: "MITRE / CVE RAG match",
    desc: "Vector-similarity searches the full MITRE ATT&CK Enterprise matrix (697 techniques) in Qdrant to map each anomaly to one or more technique IDs.",
  },
  {
    name: "Strategist",
    role: "predict next steps",
    desc: "Traverses a Neo4j kill-chain graph to predict likely attacker next moves and persists the attack graph for analysts to inspect.",
  },
  {
    name: "Commander",
    role: "explain + recommend",
    desc: "Generates a plain-language explanation and a deterministic set of containment actions. No Threat is surfaced without confidence, MITRE mapping, and a recommended action.",
  },
];

function HowItWorks() {
  return (
    <section
      id="how-it-works"
      style={{
        borderTop: "1px solid rgba(20,23,26,0.08)",
        padding: "80px 48px",
        maxWidth: 1200,
        margin: "0 auto",
      }}
    >
      <p
        style={{
          fontFamily: "var(--font-mono), monospace",
          fontSize: 10,
          fontWeight: 600,
          letterSpacing: "0.2em",
          textTransform: "uppercase",
          color: "rgba(20,23,26,0.4)",
          marginBottom: 12,
        }}
      >
        Pipeline
      </p>
      <h2
        style={{
          fontFamily: "var(--font-display), sans-serif",
          fontWeight: 700,
          fontSize: "clamp(32px, 3.5vw, 48px)",
          letterSpacing: "-0.04em",
          color: "#14171A",
          margin: "0 0 56px",
        }}
      >
        Five agents.
        <br />
        One chain of reasoning.
      </h2>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(5, 1fr)",
          gap: 0,
          position: "relative",
        }}
      >
        {AGENTS.map((agent, i) => (
          <div key={agent.name} style={{ display: "flex", alignItems: "stretch" }}>
            <div
              style={{
                flex: 1,
                padding: "28px 20px",
                border: "1px solid rgba(20,23,26,0.1)",
                borderRight: i < AGENTS.length - 1 ? "none" : "1px solid rgba(20,23,26,0.1)",
                background: i === 2 ? "rgba(255,71,87,0.03)" : "#FAF9F6",
                transition: "background 0.2s",
              }}
              onMouseEnter={(e) => {
                (e.currentTarget as HTMLDivElement).style.background = "rgba(20,23,26,0.03)";
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLDivElement).style.background =
                  i === 2 ? "rgba(255,71,87,0.03)" : "#FAF9F6";
              }}
            >
              <div
                style={{
                  fontFamily: "var(--font-mono), monospace",
                  fontSize: 9,
                  fontWeight: 600,
                  letterSpacing: "0.2em",
                  color: "rgba(20,23,26,0.3)",
                  marginBottom: 12,
                }}
              >
                0{i + 1}
              </div>

              <div
                style={{
                  fontFamily: "var(--font-display), sans-serif",
                  fontWeight: 700,
                  fontSize: 20,
                  letterSpacing: "-0.03em",
                  color: "#14171A",
                  marginBottom: 6,
                }}
              >
                {agent.name}
              </div>

              <div
                style={{
                  fontFamily: "var(--font-mono), monospace",
                  fontSize: 9,
                  fontWeight: 600,
                  letterSpacing: "0.15em",
                  textTransform: "uppercase",
                  color: i === 2 ? "#FF4757" : "rgba(20,23,26,0.45)",
                  marginBottom: 16,
                }}
              >
                {agent.role}
              </div>

              <p
                style={{
                  fontFamily: "var(--font-body), sans-serif",
                  fontSize: 12.5,
                  lineHeight: 1.7,
                  color: "rgba(20,23,26,0.58)",
                  margin: 0,
                }}
              >
                {agent.desc}
              </p>
            </div>

            {i < AGENTS.length - 1 && (
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  padding: "0 0",
                  color: "rgba(20,23,26,0.2)",
                  position: "relative",
                  zIndex: 1,
                }}
              >
                <svg
                  width="20"
                  height="20"
                  viewBox="0 0 20 20"
                  fill="none"
                  style={{ position: "absolute", right: -10, zIndex: 2 }}
                >
                  <path
                    d="M4 10h12M11 4l6 6-6 6"
                    stroke="rgba(20,23,26,0.25)"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </div>
            )}
          </div>
        ))}
      </div>

      <div
        style={{
          marginTop: 16,
          fontFamily: "var(--font-mono), monospace",
          fontSize: 9,
          fontWeight: 500,
          letterSpacing: "0.2em",
          color: "rgba(20,23,26,0.3)",
          textTransform: "uppercase",
          textAlign: "center",
        }}
      >
        Telemetry ──▶ Sentinel ──▶ Oracle ──▶[anomalous]──▶ Athena ──▶ Strategist ──▶ Commander
      </div>
    </section>
  );
}

const STATS = [
  { value: "5", label: "Autonomous agents" },
  { value: "697", label: "MITRE ATT&CK techniques indexed" },
  { value: "3×", label: "Confidence + evidence + action\non every threat, always" },
  { value: "0", label: "Threats surfaced without a\nrecommended containment action" },
];

const BUILT_WITH = [
  "Next.js 15",
  "FastAPI",
  "LangGraph",
  "Qdrant",
  "Neo4j",
  "Ollama",
];

function ProofRow() {
  return (
    <section
      style={{
        borderTop: "1px solid rgba(20,23,26,0.08)",
        padding: "72px 48px",
        maxWidth: 1200,
        margin: "0 auto",
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: "0",
          marginBottom: 64,
        }}
      >
        {STATS.map((s, i) => (
          <div
            key={s.value + i}
            style={{
              padding: "32px 28px",
              borderLeft: i === 0 ? "1px solid rgba(20,23,26,0.1)" : "none",
              borderTop: "1px solid rgba(20,23,26,0.1)",
              borderBottom: "1px solid rgba(20,23,26,0.1)",
              borderRight: "1px solid rgba(20,23,26,0.1)",
            }}
          >
            <div
              style={{
                fontFamily: "var(--font-display), sans-serif",
                fontWeight: 700,
                fontSize: 52,
                letterSpacing: "-0.05em",
                color: i === 3 ? "#FF4757" : "#14171A",
                lineHeight: 1,
                marginBottom: 10,
              }}
            >
              {s.value}
            </div>
            <div
              style={{
                fontFamily: "var(--font-body), sans-serif",
                fontSize: 13,
                color: "rgba(20,23,26,0.5)",
                lineHeight: 1.5,
                whiteSpace: "pre-line",
              }}
            >
              {s.label}
            </div>
          </div>
        ))}
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 24, flexWrap: "wrap" }}>
        <span
          style={{
            fontFamily: "var(--font-mono), monospace",
            fontSize: 9,
            fontWeight: 600,
            letterSpacing: "0.2em",
            textTransform: "uppercase",
            color: "rgba(20,23,26,0.3)",
          }}
        >
          Built with
        </span>
        {BUILT_WITH.map((tech) => (
          <span
            key={tech}
            style={{
              fontFamily: "var(--font-mono), monospace",
              fontSize: 11,
              fontWeight: 500,
              letterSpacing: "0.08em",
              color: "rgba(20,23,26,0.5)",
              border: "1px solid rgba(20,23,26,0.15)",
              padding: "5px 12px",
              borderRadius: 4,
            }}
          >
            {tech}
          </span>
        ))}
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer
      style={{
        borderTop: "1px solid rgba(20,23,26,0.1)",
        padding: "28px 48px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        maxWidth: 1200,
        margin: "0 auto",
      }}
    >
      <span
        style={{
          fontFamily: "var(--font-mono), monospace",
          fontSize: 10,
          fontWeight: 600,
          letterSpacing: "0.16em",
          textTransform: "uppercase",
          color: "rgba(20,23,26,0.35)",
        }}
      >
        AEGIS — Artificial Executive Guardian Intelligence System
      </span>

      <div style={{ display: "flex", gap: 24, alignItems: "center" }}>
        <a
          href="https://github.com/meowporium"
          style={{
            fontFamily: "var(--font-mono), monospace",
            fontSize: 10,
            letterSpacing: "0.14em",
            textTransform: "uppercase",
            color: "rgba(20,23,26,0.4)",
            textDecoration: "none",
            transition: "color 0.15s",
          }}
          onMouseEnter={(e) => (e.currentTarget.style.color = "#14171A")}
          onMouseLeave={(e) => (e.currentTarget.style.color = "rgba(20,23,26,0.4)")}
        >
          GitHub
        </a>
        <span
          style={{
            fontFamily: "var(--font-mono), monospace",
            fontSize: 10,
            letterSpacing: "0.12em",
            color: "rgba(20,23,26,0.3)",
          }}
        >
          MIT License
        </span>
      </div>
    </footer>
  );
}

export default function LandingPage() {
  return (
    <div style={{ minHeight: "100vh", background: "#FAF9F6" }}>
      <Nav />
      <Hero />
      <HowItWorks />
      <ProofRow />
      <Footer />
    </div>
  );
}
