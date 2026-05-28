# Decision Matrix — Architecture Selection

This is the full decision logic referenced by `SKILL.md` Phase 2. Apply the deterministic
rules first; fall back to weighted scoring only for genuine ambiguity.

## Table of contents
1. [Paradigm cards (when each fits / fails)](#1-paradigm-cards)
2. [Deterministic threshold rules](#2-deterministic-threshold-rules)
3. [Weighted scoring model](#3-weighted-scoring-model)
4. [Probabilistic interpretation](#4-probabilistic-interpretation)
5. [The Strangler Fig (how to extract a service safely)](#5-the-strangler-fig)

---

## 1. Paradigm cards

### Modular Monolith — *the default*
Single deployable unit; internal module boundaries enforced by package structure and
build-tool boundaries (Spring Modulith, Java modules, Go `internal/`, Python sub-packages
with explicit import rules), plus database-per-module logical schemas.
- **Use when**: team < 20, single deploy cadence, ACID across most operations, low ops
  maturity.
- **Failure modes**: boundary erosion (sneaky cross-module imports), the database becomes
  a god-schema, deploy contention as the team grows.
- **Cost**: lowest — one CI/CD pipeline, one runtime image, one observability surface.

### Microservices
Independently deployable services with private databases.
- **Use when**: team > 30 in "two-pizza" units (~8–10 each), parts have radically
  different scaling/tech needs, regulated isolation is required, independent release cadence
  is a real business driver.
- **Failure modes**: distributed-monolith pitfalls (sync RPC chains, shared DB), cascading
  failures without circuit breakers, cross-boundary debugging cost, eventual-consistency
  bugs.
- **Cost**: high — service mesh, central observability, deployment orchestration, contract
  testing.

### Serverless / FaaS
Stateless functions on a cloud runtime (Lambda, Cloud Functions, Azure Functions).
- **Use when**: bursty, event-driven, async, or batch work; spiky traffic with low average;
  rapid prototyping; glue between managed services.
- **Failure modes**: cold starts (100 ms–seconds, can cascade in function chains), hard
  timeouts (~29 s on AWS API Gateway), vendor lock-in, debugging across event hops,
  "double-billing" on sync function-calls-function chains, provisioned-concurrency cost
  that defeats the pay-per-use premise.
- **Cost**: very low at low scale; can spike unpredictably under sustained load.

### Event-Driven Architecture — *an add-on, rarely a whole system*
Asynchronous pub/sub via Kafka, EventBridge, RabbitMQ, NATS. Often paired with the Saga
pattern (orchestration via Temporal/Conductor, or choreography via raw events) for
cross-service workflows.
- **Use when**: cross-service business transactions, audit-trail/event-sourcing needs,
  async fanout, real-time analytics.
- **Failure modes**: ordering/duplicates, eventual-consistency surprises, dead-letter
  handling, "spaghetti choreography" without a control plane.

### Decentralized / P2P data sharding — *niche*
DHT/consensus-based storage (CRDTs, Raft, blockchain-adjacent).
- **Use when**: edge-first, partition-tolerant, sovereignty-sensitive, or low-trust
  environments.
- **Failure modes**: operational complexity, observability gaps, partition-recovery
  semantics. Rarely the right call for a line-of-business backend.

---

## 2. Deterministic threshold rules

Evaluate **in order; first match wins.**

```
RULE 1 — SERVERLESS_FIRST
  IF (avg_traffic < 1 req/s OR traffic_is_bursty_>10x_baseline)
     AND latency_p95_target >= 300ms
     AND workload_is_stateless_and_short(<10s execution)
     AND team_size <= 5
  THEN architecture = FaaS
       runtime = AWS Lambda / Cloud Functions / Azure Functions
       gateway = AWS API Gateway / Cloud Endpoints

RULE 2 — MONOLITH_FIRST            (the default landing spot)
  IF team_size <= 20
     AND peak_load < 1000 req/s
     AND no_independent_deploy_pressure
     AND data_consistency_strong_required
  THEN architecture = MODULAR_MONOLITH
       layout = domain-package (zhanymkanov / Netflix Dispatch)

RULE 3 — EVENT_DRIVEN_CORE         (additive overlay)
  IF workflows_span_>=3_services
     OR audit_trail_or_event_sourcing_required
     OR async_fanout_is_dominant_pattern
  THEN add EVENT_BUS (Kafka if >50k msg/s, else SQS/RabbitMQ/NATS)
       add SAGA_ORCHESTRATOR (Temporal) for any workflow >2 steps

RULE 4 — SELECTIVE_MICROSERVICES
  IF MONOLITH_FIRST passed BUT one or more of:
       hot_path_traffic > 10x_average
       hot_path_needs_different_tech (ML, GPU, realtime)
       compliance_isolation_required (PCI/HIPAA boundary)
  THEN keep MODULAR_MONOLITH + extract 1–5 services via STRANGLER_FIG

RULE 5 — FULL_MICROSERVICES
  IF team_size > 50
     AND >= 5 independent product domains
     AND ops_maturity >= "k8s + service mesh + central observability"
     AND budget allows mesh + tracing + contract-testing stack
  THEN architecture = MICROSERVICES
       baseline = k8s + Istio/Linkerd + OTel + Temporal

RULE 6 — DECENTRALIZED
  IF data_sovereignty_per_region_required
     OR edge_first_low_trust_environment
  THEN consider P2P/sharded design — otherwise default UP one level
```

Rules 3 is an **overlay**: it can apply on top of a monolith or microservices base. Rules
1, 2, 5, 6 are mutually exclusive base choices; Rule 4 is "monolith base + targeted
extraction."

---

## 3. Weighted scoring model

For ambiguous cases (no rule cleanly fires, or two compete). Score each dimension 0–5,
multiply by its weight, sum. The `scripts/score_architecture.py` helper does this for you.

| Dimension | Weight | Score 0 (Monolith) | Score 5 (Microservices) |
|---|---|---|---|
| Team size | 3 | ≤5 | >50 |
| Peak RPS on hottest path | 2 | <100 | >10k |
| Independent deploy cadence required | 3 | One deploy/day fine | Per-service per-hour |
| Domain count w/ distinct bounded contexts | 2 | 1 | ≥6 |
| Tech heterogeneity (ML/GPU/realtime) | 2 | Uniform | Mixed mandatory |
| Compliance isolation | 2 | None | Strict PCI/HIPAA per-domain |
| Ops maturity (k8s/mesh/observability) | 2 | None | Mature platform team |
| Data-consistency requirements | -2 | Eventual OK | Strong ACID across boundaries |
| Real-time latency p95 budget | -1 | Tolerant >500ms | Strict <50ms |
| Budget vs distributed-systems cost | -2 | Lean | Generous |

Note the negative weights: strong consistency, tight latency, and a lean budget all
**penalize** the microservices score, because they make distribution more painful.

Compute `S = Σ(weight × score)`. Raw range ≈ −25 to +110. Bands:

- `S < 25` → **Modular Monolith**
- `25 ≤ S < 50` → **Modular Monolith + selective extraction (1–3 services)**
- `50 ≤ S < 75` → **Selective microservices (5–10) with a shared platform**
- `S ≥ 75` → **Full microservices on a managed platform**

---

## 4. Probabilistic interpretation

Inputs are estimates, so treat each dimension score as a draw from `N(score, 1)`. Run
1,000 Monte Carlo samples and produce a distribution over bands. Pick the **modal band**,
but if the **second-modal band holds >30% of the mass**, the decision is genuinely close —
**stop and ask the user a clarifying question** instead of committing. The scoring script
prints this distribution and the >30% flag automatically.

This is the single most important guardrail in the matrix: it stops the agent from
confidently scaffolding microservices on a borderline score, which is the expensive
mistake to undo.

---

## 5. The Strangler Fig

When Rule 4 or a re-evaluation says "extract a service," **never big-bang rewrite.** Use
the Strangler Fig pattern:

1. Put a façade/router (the gateway) in front of the monolith.
2. Pick the *one* bounded context to extract — usually the hot path or the
   compliance-isolated one.
3. Build the new service with its **own** database; copy/migrate just that context's data.
4. Route that context's traffic to the new service via the façade; the monolith keeps
   serving everything else.
5. Verify with shadow/dual-write or contract tests, then delete the old code path.
6. Repeat for the next context only when there is a concrete reason.

Stop extracting the moment the remaining monolith is comfortable. A modular monolith with
two extracted hot-path services is a perfectly good steady state — you do not have to reach
"full microservices."
