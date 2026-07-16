# AEGIS
### Artificial Executive Guardian Intelligence System
**"The AI Commander for Cyber Defense."**

AEGIS is an autonomous AI security commander: it continuously ingests security
telemetry, detects behavioral anomalies, predicts attacker intent against
MITRE ATT&CK, explains its reasoning in plain language, and recommends
containment actions — with a human approving every action until the future
Vulcan execution agent is production-ready.

This repository is the **foundation**, not a finished product: five agents
are wired into a live, working pipeline; the sixth (Vulcan) is scaffolded but
intentionally inert. See [`ROADMAP.md`](./ROADMAP.md) for what's next.

---

## Architecture at a glance

```
Telemetry ──▶ Sentinel ──▶ Oracle ──▶ Athena ──▶ Strategist ──▶ Commander
              (collect/     (anomaly    (MITRE/CVE   (predict      (explain +
               normalize)    scoring)    RAG match)   next steps)   recommend)
                                                            │
                                                            ▼
                                                    Neo4j attack graph
                                                            │
                                                            ▼
                                          Postgres (Threat, MitreMapping,
                                           RecommendedAction) ──▶ Redis ──▶
                                                  WebSocket ──▶ Next.js SOC UI
```

Every agent implements one interface (`BaseAgent` in
`backend/app/agents/core/base.py`) and communicates only through that
interface plus the Redis event bus — never by importing each other directly.
LangGraph (`backend/app/agents/pipeline.py`) wires the five active agents
into a single conditional graph: `Sentinel → Oracle →[if anomalous]→ Athena →
Strategist → Commander`.

**The core contract**, enforced in code at `backend/app/services/threat_service.py`,
not just convention: *no Threat is persisted or surfaced to the UI unless it
has a confidence score, at least one MITRE ATT&CK mapping, and at least one
recommended action.* If Strategist or Commander fail to produce one of
those, the pipeline raises rather than silently shipping an unexplained alert.

---

## Repository layout

```
aegis/
├── backend/                   FastAPI + agent pipeline
│   ├── app/
│   │   ├── agents/             one package per agent, isolated
│   │   │   ├── core/            BaseAgent interface + Redis event bus
│   │   │   ├── sentinel/        collection & normalization
│   │   │   ├── oracle/          anomaly detection (Isolation Forest)
│   │   │   ├── athena/          MITRE/CVE/NIST RAG (Qdrant)
│   │   │   ├── strategist/      intent prediction, attack graph (Neo4j)
│   │   │   ├── commander/       explanation, recommendations (Ollama)
│   │   │   ├── vulcan/          FUTURE — SOAR execution, stubbed only
│   │   │   └── pipeline.py      LangGraph wiring
│   │   ├── api/v1/endpoints/    events, threats, hosts, agents, chat
│   │   ├── core/                settings + shared Redis client (single config/connection truth)
│   │   ├── database/            async SQLAlchemy session
│   │   ├── graph/                Neo4j client + NetworkX kill-chain model
│   │   ├── models/               ORM models (Postgres)
│   │   ├── rag/                  Qdrant + Sentence Transformers retrieval, MITRE ingestion
│   │   ├── schemas/              Pydantic request/response contracts
│   │   ├── services/             business logic (parsers, Redis-backed baseline store,
│   │   │                         anomaly detector, action rules, LLM client)
│   │   └── websocket/            live feed to the frontend
│   ├── alembic/                 migrations
│   └── tests/
├── frontend/                   Next.js 15 SOC command center
│   └── src/
│       ├── app/                  Dashboard, Threat Timeline, Attack Graph,
│       │                         AI Commander, Host Explorer, Threat Feed, Settings
│       ├── components/           ConfidenceRing (signature element), ThreatCard,
│       │                         Sidebar, TopStatusBar
│       ├── hooks/useLiveFeed.ts  WebSocket subscription w/ auto-reconnect
│       ├── lib/api.ts            typed REST client
│       └── types/index.ts        mirrors backend Pydantic schemas
├── scripts/demo_attack_simulation.py   seeds a baseline + injects a kill chain
└── docker-compose.yml           Postgres, Neo4j, Qdrant, Redis, Ollama, backend, frontend
```

---

## Running it

### 1. Start infrastructure + backend + frontend
```bash
cp backend/.env.example backend/.env
docker compose up --build
```
This brings up Postgres, Neo4j, Qdrant, Redis, Ollama, the FastAPI backend
(`:8000`), and the Next.js frontend (`:3000`).

### 2. Pull an LLM into Ollama (one-time)
```bash
docker exec -it aegis-ollama ollama pull llama3.1:8b
```

### 3. Seed the MITRE ATT&CK corpus (one-time)
```bash
docker exec -it aegis-backend python -m app.rag.ingest
```
Fetches the live, current ATT&CK Enterprise matrix (~700 techniques) from
MITRE's GitHub repository and writes it to both Qdrant and Postgres — takes
a few seconds with normal internet access. Falls back to a small offline
seed set if GitHub is unreachable.

### 4. Run the demo attack simulation
```bash
python scripts/demo_attack_simulation.py
```
Watch the Dashboard, Threat Timeline, Threat Feed, and Attack Graph populate
in real time as Sentinel ingests events, Oracle flags the off-hours LSASS
access, Athena maps it to `T1003.001` / `T1059.001`, Strategist predicts
lateral movement, and Commander explains the whole thing.

### Local development without Docker
```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt --break-system-packages
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```
You'll still need Postgres/Neo4j/Qdrant/Redis/Ollama reachable — either run
those five via `docker compose up postgres neo4j qdrant redis ollama` or
point the `.env` files at existing instances.

---

## Design principles this codebase actually enforces

- **Agent isolation is structural, not aspirational.** Every agent extends
  `BaseAgent`; none import each other. The LangGraph pipeline is the only
  place that sequences them, via a typed `AgentContext.upstream` dict.
- **Every AI decision carries a `reasoning` string.** `AgentResult.reasoning`
  is not optional decoration — `services/threat_service.py` refuses to persist
  a threat whose upstream agents didn't produce one.
- **Confidence + evidence + MITRE + action, always.** Enforced server-side
  (see `PipelineIntegrityError`) and visually reinforced client-side (every
  `ThreatCard` renders the `ConfidenceRing` and MITRE chips even when a field
  is unexpectedly empty, so gaps are visible during development rather than
  silently dropped).
- **Deterministic containment logic, generative explanation.** Which actions
  get recommended (`services/action_rules.py`) is rule-based and testable.
  The LLM's job is narration, not deciding what to isolate.
- **No fake AI.** Oracle's anomaly scores come from a real Isolation Forest
  fit against a rolling per-entity feature window; Athena's MITRE mappings
  come from real vector similarity search over an embedded corpus;
  Strategist's predictions come from a real (if intentionally small, for
  foundation scope) weighted kill-chain graph. Nothing is hard-coded to look
  smart in a demo — see `ROADMAP.md` for what's genuinely stubbed and why.

## Known foundation-scope limitations

- Oracle's feature set (`services/baseline.py`) is intentionally minimal —
  four interpretable features so anomaly explanations stay human-readable.
  Baseline *storage* is now Redis-backed and durable (see `ROADMAP.md` Phase
  1), but the feature set itself still needs expanding (process ancestry,
  impossible-travel geo deltas, etc.) before this catches subtler attacks.
- The MITRE ATT&CK corpus (`rag/ingest.py`) now pulls the full, live
  Enterprise matrix (697 techniques) from MITRE's official repository —
  but CVE/NIST/CERT ingestion (mentioned in the original brief) isn't built
  yet, and the kill-chain transition graph in `graph/attack_path.py` still
  only models 5 of those 697 techniques, so predicted-next-step coverage is
  narrower than the technique-matching coverage.
- The kill-chain transition graph in `graph/attack_path.py` is hand-authored
  from common intrusion patterns, not learned from incident data.
- Vulcan is a stub by design — no action executes without a human clicking
  approve, and Vulcan doesn't even have real playbook integrations yet.
