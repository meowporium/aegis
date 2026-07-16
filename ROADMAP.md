# AEGIS Development Roadmap

This tracks what's real today vs. what's next. Nothing below "Phase 0" is
implemented yet — the goal of this document is to make that boundary
unambiguous, not to oversell the foundation.

## Phase 0 — Foundation (this repository, done)

- [x] Clean-architecture backend skeleton (`api/agents/core/models/services/database/rag/graph/websocket/schemas`)
- [x] `BaseAgent` interface + Redis event bus — agent isolation is enforced structurally
- [x] Sentinel: raw event acceptance + normalization (auth + EDR parsers as reference implementations)
- [x] Oracle: real Isolation Forest anomaly scoring against a **Redis-backed** rolling per-entity baseline (see Phase 1, below — this was hardened past the original in-memory version), with feature-level explanation
- [x] Athena: real Qdrant + Sentence Transformers retrieval over the **full MITRE ATT&CK Enterprise corpus** (697 techniques, see Phase 1)
- [x] Strategist: composite confidence scoring + NetworkX kill-chain next-step prediction + Neo4j graph writes
- [x] Commander: Ollama-backed natural-language explanation with a structured, evidence-grounded fallback if the LLM is unreachable; deterministic action recommendations (technique-level + tactic-level fallback, see Phase 1)
- [x] Vulcan: interface-only stub — proves the 6-agent contract without enabling autonomous execution
- [x] LangGraph pipeline wiring all five active agents with conditional routing
- [x] Postgres schema: Host, Identity, Event, Anomaly, Threat, MitreTechnique, ThreatMitreMapping, RecommendedAction, AgentRun, CommanderConversation/Message
- [x] Contract enforcement: `PipelineIntegrityError` refuses to persist a threat missing MITRE mapping or recommended action
- [x] REST API: events ingestion, threat listing/detail/status, action approval, host listing, agent status, Commander chat
- [x] WebSocket live feed with a defined event contract (`event.ingested` / `anomaly.detected` / `threat.created` / `agent.status`)
- [x] Next.js 15 frontend: all 7 required views scaffolded, Dashboard and Threat Timeline fully data-driven, Attack Graph rendering real React Flow graphs from threat data, Commander Chat wired end-to-end
- [x] Design system: tactical HUD tokens, the Confidence Ring as a recurring signature element tying every threat/host/citation back to "how sure, and why"
- [x] Docker Compose for the full stack; verified backend imports cleanly and frontend builds cleanly (see verification notes below)
- [x] Demo attack simulation script for exercising the pipeline end-to-end without real log sources

## Phase 1 — Harden the detection core

1. [x] **Persist Oracle's baseline in Redis.** `services/anomaly_detector.py` no longer holds an in-memory
   `deque` — baseline history now lives in `services/baseline_store.py`
   (`BaselineStore`), a Redis List per entity (`aegis:baseline:{entity_key}`),
   so restarts and multi-worker deployments share one consistent behavioral
   memory instead of each worker inventing its own. The fitted
   `IsolationForest` model itself stays in a small per-process cache — that
   part is a derived artifact, safe to keep local since every worker
   converges to the same decision from the same shared data. Fitting/scoring
   (CPU-bound, scikit-learn is synchronous) now runs via `asyncio.to_thread`
   so it can't block the event loop. **Verified against a real, live Redis
   instance**: two independent `AnomalyDetector` instances (simulating two
   API workers) sharing one Redis correctly converged on the same baseline
   and the same anomaly score (0.885) for an injected off-hours LSASS
   access; a freshly constructed detector (simulating a process restart)
   still saw the full prior history instead of starting cold.
2. [x] **Real MITRE ATT&CK ingestion pipeline.** `rag/ingest.py` now pulls
   the live ATT&CK Enterprise STIX 2.1 bundle from MITRE's official CTI
   repository (697 active, non-revoked, non-deprecated techniques as of this
   writing) instead of a 5-entry hard-coded seed, strips inline citation
   markers before embedding, and dual-writes to Qdrant (for Athena's
   retrieval) *and* Postgres's `mitre_techniques` table using a deterministic
   `uuid5`-based point ID (idempotent re-ingestion, no duplicates, and no
   collision with future non-MITRE corpora sharing the same collection).
   Falls back to a small offline seed corpus if GitHub is unreachable, for
   air-gapped/restricted-egress deployments. **This also fixed a real latent
   bug**: `ThreatMitreMapping.technique_id` foreign-keys against
   `mitre_techniques.technique_id`, and nothing previously populated that
   table — the first time Strategist matched any technique, persisting the
   threat would have failed with a Postgres foreign-key violation. Verified
   directly: reproduced the violation against a live Postgres instance
   *before* running ingestion, then confirmed the identical insert succeeds
   after — and that re-running ingestion twice leaves exactly 697 rows
   (upsert, not duplicate insert).
3. [x] **Action recommendations now cover the full corpus.** The old
   5-entry `_TECHNIQUE_ACTION_MAP` in `services/action_rules.py` only had
   opinions about the original seed techniques — with 697 techniques now
   matchable, everything else would have silently fallen through to a
   generic "notify analyst." Added a tactic-level fallback map (~14 ATT&CK
   tactics) so every matched technique gets a specific action even without a
   hand-tuned technique-level rule.
4. **Persist Events/Anomalies to Postgres from the pipeline**, not just
   Threats. Today only anomalous threats are written; wiring the full Event
   → Anomaly → Threat chain into Postgres unlocks historical analysis and a
   real Host Explorer risk-score feed.
5. **Expand the feature set.** Add process-ancestry depth, rare
   parent/child process pairs, impossible-travel geo deltas, and data-volume
   z-scores — the current four features are intentionally minimal for
   explainability during the hackathon build, independent of the
   Redis-backed storage swap in item 1.
6. **CVE/NIST/CERT ingestion.** Same `upsert_documents`/dual-write pattern
   as the MITRE pipeline, different loaders (NVD's CVE API, CERT advisory
   feeds) — not yet built.
7. **Real MITRE-informed action rules.** The tactic-level fallback (item 3)
   is a reasonable default, not a substitute for hand-tuning the highest-
   value techniques as they show up in real detections.
8. **Learn the kill-chain graph from data** instead of hand-authoring
   transitions in `graph/attack_path.py`, once there's enough labeled
   incident history (or a public dataset) to train on. With 697 techniques
   now retrievable but only 5 represented in the kill-chain transition
   graph, predicted-next-step coverage is the next visible gap.

## Phase 2 — Operationalize

6. **Vulcan v1**: wire the first real SOAR playbook (host isolation via a
   sandboxed/mock EDR API) behind the existing `RecommendedAction` approval
   gate. Ship with a hard kill switch and an audit trail before touching
   anything closer to production traffic.
7. **AgentRun telemetry wired into `/agents/status`**, replacing the current
   static roster with real last-run timestamps, durations, and error rates
   pulled from the `AgentRun` table.
8. **Auth & multi-tenant access control** — none exists yet; every endpoint
   is open. Needed before this touches real telemetry.
9. **Executive report generation** (PDF/Word export of a Commander
   narrative + attack graph + timeline for a given incident) — the
   `CommanderConversation` model and `docx`/`pdf` tooling already exist
   independently; this phase wires them together.
10. **Alerting integrations** (Slack/email/PagerDuty) triggered off
    `threat.created` on the Redis bus — the event bus is already the right
    seam for this, no core changes needed.

## Phase 3 — Scale

11. Real log-source collectors for Sentinel (beyond the current push-API):
    Windows Event Log, syslog tailing, cloud provider audit-log streaming.
12. Horizontal scaling of the FastAPI backend behind a load balancer, with
    the Redis-backed baseline from Phase 1 as a prerequisite.
13. Neo4j graph algorithms (community detection, shortest-path) for
    multi-host attack campaigns spanning more than one Threat record.
14. Model evaluation harness: replay historical (labeled) incident data
    through the pipeline and score Oracle/Strategist precision/recall before
    every deployment.

---

## Verification notes (what's been checked, not just written)

**Foundation (Phase 0):** every backend Python module was compiled and the
FastAPI app was imported end-to-end with all real dependencies installed
(FastAPI, SQLAlchemy, LangGraph, LangChain, Qdrant client, Neo4j driver,
Sentence Transformers, scikit-learn) — the full route table wires up
correctly. The kill-chain predictor was exercised directly and correctly
surfaces PowerShell execution and RDP lateral movement as the likely next
steps after `T1078` (Valid Accounts). The Next.js frontend was installed,
type-checked with `tsc --noEmit`, and built with `next build`, producing all
7 routes with no errors.

**Phase 1 hardening — tested against real, live infrastructure, not mocks:**
- Installed and ran a real `redis-server` locally. Confirmed two independent
  `AnomalyDetector` instances sharing that Redis converge on an identical
  baseline and identical anomaly scores for the same entity (0.500 for
  routine logins, 0.885 for an injected off-hours LSASS access, matching the
  original in-memory implementation's numbers exactly — behavior preserved,
  durability gained). Confirmed a freshly constructed detector — simulating
  a process restart — still saw the prior 26-sample history instead of
  starting cold.
- Installed and ran a real PostgreSQL 16 instance. Created the full schema,
  including the `threat_mitre_mappings -> mitre_techniques` foreign key.
  **Reproduced the latent FK-violation bug directly**: inserting a Threat +
  ThreatMitreMapping before running MITRE ingestion failed with a real
  `ForeignKeyViolationError`, exactly as it would have in a fresh deployment
  of the pre-hardening code. Then ran the real ingestion (fetched the live
  697-technique bundle from GitHub in under a second, wrote all 697 rows to
  Postgres in 1.7s total) and confirmed the identical insert now succeeds.
  Re-ran ingestion a second time and confirmed the row count stayed at 697
  (idempotent upsert, not a duplicate insert).
- Fetched and parsed the real MITRE ATT&CK Enterprise STIX bundle through
  the actual `fetch_active_techniques()` function (not a scratch script):
  697 active techniques, correct tactic humanization ("Credential Access",
  "Stealth, Persistence, Privilege Escalation, Initial Access"), citation
  markers correctly stripped from descriptions.
- Verified the Qdrant point-ID scheme directly: deterministic (stable across
  repeated calls, required for idempotent re-ingestion), valid UUIDs, and
  collision-free both within the corpus and across a simulated future
  `cve:` namespace sharing the same collection.
- **Not verified live in this pass**: the actual embedding model
  (`sentence-transformers/all-MiniLM-L6-v2`) could not be downloaded in this
  sandboxed environment — its host, `huggingface.co`, is outside this
  environment's network allowlist (`github.com` and `raw.githubusercontent.com`,
  used for the MITRE fetch, are allowed; `huggingface.co` is not). This is an
  environment restriction, not a code defect — the same call succeeds in any
  normal deployment with internet access, and the `RagService` lazy-loading
  fix from Phase 0 (embedder loads on first use, not at import time) exists
  specifically so a blocked or slow model download degrades gracefully
  instead of preventing the API from starting. Running the full Qdrant
  embed → upsert → semantic-search path against a live model is worth doing
  once this runs somewhere with normal egress.
