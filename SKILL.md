---
name: backend-architect
description: >-
  Interviews the user about their project, selects the optimal backend architecture
  with a deterministic + weighted decision matrix, and scaffolds a secure, modular,
  production-grade codebase across Python/FastAPI, Node/NestJS, Go, and Java/Spring Boot.
  Use this skill whenever the user wants to start a new backend, API, or service; asks
  "what architecture should I use", "monolith vs microservices", "how should I structure
  my backend", "scaffold a backend/API", "set up a secure backend", or mentions building
  a server, REST/GraphQL API, auth system, or service boundary — even if they don't say
  the word "architecture". Also use it to review or harden an existing backend against
  OWASP Top 10:2025 and zero-trust baselines.
version: 1.0.0
license: MIT
author: Backend Architect contributors
tags:
  - backend
  - architecture
  - security
  - scaffolding
  - fastapi
  - nestjs
  - go
  - spring-boot
  - owasp
---

# Backend Architect

This skill turns a short conversation about a project into a **defensible architecture
decision** and a **secure, modular scaffold**. It exists because LLMs left to free-form
a backend tend to pick microservices by default, scatter files by technical layer,
hallucinate packages, and ship insecure defaults. This skill replaces guesswork with an
explicit decision matrix, a fixed file template per domain, an always-on security
baseline, and a post-generation validation gate.

The guidance here is grounded in a four-pillar research report (CNCF surveys, OWASP
Top 10:2025, NIST SP 800-207 zero-trust, `zhanymkanov/fastapi-best-practices`, and the
2025 USENIX/Veracode studies on LLM code generation). You do not need to re-derive any
of it — follow the workflow.

## The workflow at a glance

Run these phases **in order**. Do not skip the interview, and do not start writing code
before the architecture and language are decided.

1. **Intake** — interview the user; collect the decision inputs.
2. **Decide architecture** — apply deterministic rules, then weighted scoring for ties.
3. **Choose language/framework** — from preference or workload signals.
4. **Scaffold** — generate files in the mandatory order, one bounded context at a time.
5. **Apply security defaults** — always-on, non-negotiable baseline.
6. **Validate** — run the post-generation gate; round-trip failures back once.
7. **Document** — emit README, AGENTS.md, ADR, compose, and CI.

---

## Phase 1 — Intake interview

Your first job is to **gather information about the project**. Ask the questions below.
If you are in an interface with interactive choice buttons (e.g. a chat UI with a
multiple-choice tool), present the enum questions as choices — it is far easier for the
user than typing. Otherwise ask them in prose, grouped, and accept partial answers.

**Do not interrogate.** Ask the high-signal questions first; infer the rest from what the
user already told you (their stack, their domain, the scale they describe). If the user
gives you a rich brief up front, extract the answers from it and only ask about genuine
gaps. State any assumption you make inline so the user can correct it.

Collect these inputs (the parenthetical is the field name used by the scoring script):

| What to ask | Field | Type |
|---|---|---|
| Project name + one-line description | `project` | text |
| How many engineers today, and in ~12 months? | `team_size` | int (use the larger) |
| Average requests/sec on a normal day? | `avg_rps` | int |
| Peak requests/sec, and how spiky (e.g. 10× baseline)? | `peak_rps`, `burstiness` | int, float |
| p95 latency budget on the hottest path (ms)? | `latency_p95_ms` | int |
| How many distinct business domains? Name them. | `domain_count`, `domains[]` | int, list |
| Any ML / GPU / real-time parts with different needs? | `tech_heterogeneity` | `uniform` \| `mixed` |
| Compliance regime? | `compliance` | `none`\|`pci`\|`hipaa`\|`gdpr`\|`soc2`\|`multi` |
| Ops maturity today? | `ops_maturity` | `none`\|`basic`\|`k8s`\|`mesh` |
| Need strong ACID across operations, or is eventual consistency OK? | `data_consistency` | `strong`\|`eventual` |
| How independently must parts deploy? | `deploy_pressure` | `low`\|`medium`\|`high` |
| Language/framework preference? | `language` | `python`\|`typescript`\|`go`\|`java`\|`auto` |
| Budget for infra + distributed-systems overhead? | `budget` | `lean`\|`standard`\|`generous` |
| Deployment target? | `deploy_target` | `vm`\|`containers`\|`k8s`\|`serverless`\|`managed` |

If the user is non-technical or unsure, offer sensible defaults: a small team, Postgres,
containers, no special compliance, `auto` language. Tell them what you assumed.

---

## Phase 2 — Decide the architecture

Apply the **deterministic threshold rules first** (evaluate in order, first match wins).
The full rule text with thresholds and rationale is in
`references/decision-matrix.md` — read it now if you have not. The short form:

- **Rule 1 — Serverless/FaaS**: very low average traffic *or* bursty >10× baseline, AND
  p95 budget ≥ 300 ms, AND stateless short (<10 s) work, AND team ≤ 5.
- **Rule 2 — Modular Monolith** (the default): team ≤ 20, peak < 1000 req/s, no strong
  independent-deploy pressure, strong consistency needed.
- **Rule 3 — Event-driven core** (an *add-on*, not a base): workflows span ≥ 3 domains,
  *or* audit-trail/event-sourcing needed, *or* async fanout dominates → add an event bus
  + a saga orchestrator for any workflow >2 steps.
- **Rule 4 — Selective microservices**: Rule 2 held, but a hot path needs ≥10× scaling,
  *or* different tech (ML/GPU/realtime), *or* compliance isolation → keep the monolith and
  extract 1–5 services via the **Strangler Fig** (never big-bang).
- **Rule 5 — Full microservices**: team > 50, ≥ 5 independent domains, ops maturity at
  k8s + mesh + central observability, and budget allows the mesh/tracing/contract-testing
  stack.
- **Rule 6 — Decentralized/P2P**: per-region data sovereignty or edge-first low-trust —
  niche; otherwise default up one level.

**When it is ambiguous** (no rule cleanly fires, or two could), run the weighted scorer:

```bash
python scripts/score_architecture.py \
  --team-size 18 --peak-rps 800 --avg-rps 40 --latency-p95-ms 150 \
  --domain-count 3 --tech-heterogeneity uniform --compliance none \
  --ops-maturity basic --data-consistency strong --budget standard
```

It computes `S = Σ(weight × score)`, maps `S` to a band, and runs a 1,000-sample Monte
Carlo to report a distribution over bands. **If the second-most-likely band has >30% of
the probability mass, stop and ask the user a clarifying question** rather than committing
— that is the "talk to a human" signal. Bands:

- `S < 25` → Modular Monolith
- `25 ≤ S < 50` → Modular Monolith + selective extraction (1–3 services)
- `50 ≤ S < 75` → Selective microservices (5–10) on a shared platform
- `S ≥ 75` → Full microservices on a managed platform

**Bias toward the simpler architecture.** The industry has retreated from
microservices-by-default; a modular monolith you can extract later beats a distributed
monolith you cannot un-distribute. Record the decision and its inputs in the ADR (Phase 7).

---

## Phase 3 — Choose the language and framework

- If `language` is set (not `auto`), use it.
- `auto` + data/ML-heavy team → **Python / FastAPI**.
- `auto` + web/full-stack JS team → **Node / NestJS**.
- `auto` + p95 < 50 ms or systems-level → **Go**.
- `auto` + large enterprise / JVM shop → **Java / Spring Boot**.

When in doubt for a general web backend, default to **FastAPI** (Python) — it has the
richest, most LLM-friendly best-practice template. Confirm the choice with the user.

---

## Phase 4 — Scaffold the codebase

**Organize by bounded context (business domain), never by technical layer.** One package
per domain, internally layered, externally opaque. This is both the maintainability
best practice and the layout most resilient to LLM scaffolding (each file's context is
self-contained, so hallucination drops sharply).

Read the framework-specific reference before generating — it has the exact directory tree,
the file template, the import rules, and the pinned-version compatibility matrix:

- Python/FastAPI → `references/scaffolding-fastapi.md` (the nine-file domain template)
- Node/NestJS → `references/scaffolding-nestjs.md`
- Go → `references/scaffolding-go.md` (hexagonal per context)
- Java/Spring Boot → `references/scaffolding-spring.md`

**Generation order is mandatory** (it minimizes forward references and broken DI). For
each bounded context, always generate in this sequence:

```
models (DB shape) → schemas/DTOs (wire shape) → service (logic)
  → dependencies/guards (validators) → router/controller (endpoints)
  → wire into the app entrypoint
```

Always scaffold the `auth` and `users` contexts first (every project needs them), then
each business domain the user named. Every domain uses the **identical file template** —
once the agent has written `auth/`, every other domain is a copy-rename, which keeps the
model consistent.

Read `references/llm-anti-patterns.md` for the structural constraints that keep generated
code coherent: file-size budgets (soft 400 / hard 800 lines), explicit named imports only
(no wildcards, no deep paths), single dependency direction
(Domain ← Application ← Infrastructure ← Web), per-domain settings with env prefixes, and
the anti-pattern checklist to self-review every file against.

---

## Phase 5 — Apply security defaults (always-on)

These are **non-negotiable and applied by default** — the user does not have to ask. The
full baseline, mapped to OWASP Top 10:2025 and NIST SP 800-207, is in
`references/security-baseline.md`. Read it before wiring auth. The essentials:

- **AuthN**: OIDC + PKCE. RS256 JWTs. Access tokens ~15 min. Refresh tokens single-use,
  rotated on every refresh, with **family-based reuse detection** (invalidate the whole
  family on detected reuse). Store refresh tokens in **HttpOnly, Secure, SameSite=Strict
  cookies — never `localStorage`**.
- **AuthZ**: layered — coarse RBAC from JWT claims at middleware → fine-grained policy via
  **OPA (Rego)** sidecar (or **Casbin** in-process if there is no mesh) → record-ownership
  check in the service layer (`creator_id == current_user.id`). Deny by default.
- **Input validation**: every request body and query, via Pydantic v2 / class-validator /
  Bean Validation / go-playground/validator. Parameterized queries only (ORM-enforced).
- **Rate limiting**: token bucket at the gateway, per-key plans, tightened on `/login`,
  `/signup`, `/password-reset`. Return `429` + `Retry-After`.
- **Transport & secrets**: TLS 1.3 only, HSTS, strict CSP, CORS allow-list. mTLS via the
  mesh in k8s. Secrets in Vault/KMS, never committed; `gitleaks` in pre-commit and CI.
- **Errors**: catch *specific* exceptions only — never bare `except Exception` around route
  bodies. Map to safe status codes; never echo stack traces in production.
- **Supply chain**: pinned versions, SBOM (CycloneDX), Dependabot/Renovate, `pip-audit` /
  `npm audit` in CI, signed artifacts (Sigstore).

---

## Phase 6 — Validate (post-generation gate)

After scaffolding, run the validation gate **in order, failing fast**. The full command
list per language is in `references/validation-and-observability.md`. The sequence:

1. Static syntax check (`py_compile` / `tsc --noEmit` / `go build` / `mvn compile`).
2. Lint + format (`ruff` / `eslint`+`prettier` / `golangci-lint` / `spotless`).
3. Type check (`mypy --strict` / `tsc --strict` / `staticcheck`).
4. **Package-existence check** — resolve every import against PyPI/npm/go.mod/Maven. This
   catches hallucinated/"slopsquatted" packages, the #1 LLM scaffolding failure.
5. Dependency-direction check (`import-linter` / `dependency-cruiser`) + unit tests.
6. Security scans (`semgrep`, `bandit`/`gosec`/`eslint-plugin-security`, `pip-audit`).
7. Secrets scan (`gitleaks`).

On any failure, feed the exact error back into the model for **one** repair attempt. If it
fails twice, stop and surface it to the user rather than thrashing.

---

## Phase 7 — Document the output

Always emit these files so the decision is auditable and future AI edits stay consistent.
Templates live in `assets/templates/` — copy and fill them:

- `README.md` — quickstart + the decision rationale (`project-README.md.template`).
- `AGENTS.md` — the machine-readable rules for subsequent edits, including the import
  discipline, the compatibility matrix, and the anti-pattern checklist
  (`AGENTS.md.template`). **This is what keeps later AI edits from drifting.**
- `docs/adr/ADR-0001-architecture-choice.md` — the deterministic + weighted scoring,
  captured (`ADR-0001-architecture-choice.md.template`).
- `docker-compose.yml` — db, redis, OPA sidecar, OTel collector
  (`docker-compose.yml.template`).
- `.github/workflows/ci.yml` — lint, type, test, audit, semgrep, gitleaks
  (`github-ci.yml.template`).

Read `references/validation-and-observability.md` for the observability defaults to bake in
(OpenTelemetry traces/metrics/logs, `/healthz` + `/readyz`, `/metrics`, correlation-ID
middleware) — these go in from day one, not retrofitted.

---

## Re-evaluation triggers

Tell the user to re-run this skill's decision phase when any of these happen: team grows
50%+, a new compliance regime applies, traffic steps up 10×, a hot path's p95 exceeds
200 ms, or there's an acquisition/merger. Architecture is a decision with a shelf life,
not a one-time choice.

## Important caveats to pass on

- The "consolidate back to monolith" trend is real but **microservices remain correct for
  many large organizations** — the matrix, not dogma, decides.
- The Prime Video ~90% cost-cut figure is one specific service, not "Amazon abandoned
  microservices." Don't over-generalize it to the user.
- OWASP Top 10:2025 was finalized January 2026; some SAST/IaC rule packs are still
  catching up to the new A03 (supply chain) and A10 (exceptional conditions) categories.
- Production deployments must still add the user's org-specific compliance, observability,
  and platform conventions on top of this scaffold.
