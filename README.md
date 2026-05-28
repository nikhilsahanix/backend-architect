# Backend Architect — an Agent Skill

> Turn a short conversation about your project into a **defensible architecture decision**
> and a **secure, modular, production-grade backend scaffold** — across Python/FastAPI,
> Node/NestJS, Go, and Java/Spring Boot.

`backend-architect` is an [Agent Skill](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)
for Claude (and any agent that supports the `SKILL.md` format). It interviews you about
your project, picks the right architecture with an explicit decision matrix instead of
defaulting to microservices, and scaffolds a codebase with security baked in by default.

It exists because LLMs left to free-form a backend tend to: reach for microservices when a
modular monolith is correct, scatter files by technical layer, hallucinate packages, and
ship insecure defaults. This skill replaces that guesswork with a deterministic + weighted
decision matrix, a fixed per-domain file template, an always-on security baseline (OWASP
Top 10:2025 + NIST zero-trust), and a post-generation validation gate.

---

## What it does

1. **Interviews you** about team size, traffic, latency budget, domains, compliance, ops
   maturity, and budget — asking only for what it can't infer.
2. **Selects an architecture** — modular monolith, selective microservices, full
   microservices, or serverless — using deterministic threshold rules, with a weighted
   Monte-Carlo scorer for ambiguous cases that *stops and asks you* when the call is close.
3. **Picks a language/framework** from your preference or your workload signals.
4. **Scaffolds the codebase** organized by bounded context, generated in a fixed order that
   minimizes the failures LLMs are prone to.
5. **Bakes in security by default** — OIDC + rotating JWTs, deny-by-default authorization
   via OPA/Casbin, gateway rate limiting, secrets management, TLS 1.3, safe error handling.
6. **Validates the output** — lint, type-check, a package-existence check that catches
   hallucinated dependencies, dependency-direction enforcement, SAST, and secret scanning.
7. **Documents the decision** — emits a README, an `AGENTS.md` (so future AI edits stay
   consistent), an ADR, a `docker-compose.yml`, and a CI workflow.

## Why it's different

- **Monolith-first, not microservices-by-default.** The matrix is grounded in the 2024–2025
  industry retreat from microservices (CNCF surveys, Prime Video's consolidation, Fowler &
  Newman's "monolith first"). It only recommends distribution when objective thresholds are
  crossed.
- **Security is not optional.** Every scaffold ships aligned to OWASP Top 10:2025 (finalized
  Jan 2026, including the new supply-chain and exceptional-conditions categories) and NIST
  SP 800-207 zero-trust.
- **Built for AI generation.** The layout, file-size budgets, import rules, and generation
  order are derived from 2025 research on *why LLMs produce broken/insecure backends*
  (USENIX package-hallucination study, Veracode's GenAI security report) and the structural
  constraints that prevent it.

---

## Installation

The skill is the folder containing `SKILL.md` (plus its `references/`, `assets/`, and
`scripts/`). Install it wherever your agent looks for skills.

### Claude Code

```bash
# Global (available in every project)
git clone https://github.com/nikhilsahanix/backend-architect.git \
  ~/.claude/skills/backend-architect

# — or — project-scoped (only this repo)
git clone https://github.com/nikhilsahanix/backend-architect.git \
  .claude/skills/backend-architect
```

Then start a new Claude Code session. Verify it's loaded:

```bash
/skills
```

### Any agent (Codex, Cursor, Gemini CLI, etc.) via the universal location

```bash
# Global
git clone https://github.com/nikhilsahanix/backend-architect.git \
  ~/.agents/skills/backend-architect
# — or project-scoped —
git clone https://github.com/nikhilsahanix/backend-architect.git \
  .agents/skills/backend-architect
```

### Via the `skills` CLI (handles placement for you)

```bash
# For Claude Code
npx skills add https://github.com/nikhilsahanix/backend-architect -a claude-code

# For all agents
npx skills add https://github.com/nikhilsahanix/backend-architect
```

### Claude.ai (web/desktop)

1. Package the skill into a `.zip` (the folder with `SKILL.md` at its root).
2. Go to **Settings → Capabilities → Skills** and upload it.
   (Skills don't sync across surfaces — upload separately on each.)

### Claude API / Agent SDK

Upload the skill folder via the Skills API and reference it in your request's skill config.
See the [Agent Skills docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview).

> **Manual install**: any of the above is just "put the folder where the agent looks." If
> you downloaded a `.zip`, `unzip backend-architect.zip -d ~/.claude/skills/` works too.

---

## Usage

Once installed, just describe what you're building. The skill triggers on intent — you
don't have to name it.

**Example prompts:**

- "I'm building a SaaS for clinics to book appointments. ~4 engineers, expecting moderate
  traffic, HIPAA matters. Help me set up the backend."
- "What architecture should I use — monolith or microservices? Here's my situation…"
- "Scaffold me a secure FastAPI backend with auth and a billing domain."
- "Review my backend against OWASP Top 10:2025 and zero-trust."

The agent will interview you (briefly), run the decision matrix, and scaffold the project
with all the docs. You can also run the scorer directly:

```bash
python scripts/score_architecture.py \
  --team-size 18 --peak-rps 800 --avg-rps 40 --latency-p95-ms 150 \
  --domain-count 3 --tech-heterogeneity uniform --compliance none \
  --ops-maturity basic --data-consistency strong --budget standard
```

It prints the weighted score, a Monte-Carlo distribution over architecture bands, and a
"talk to a human" flag when the decision is genuinely close.

---

## Repository structure

```
backend-architect/
├── SKILL.md                          # the skill: the 7-phase workflow
├── README.md                         # you are here
├── LICENSE
├── CONTRIBUTING.md
├── CHANGELOG.md
├── references/                       # loaded by the agent only when needed
│   ├── decision-matrix.md            # deterministic rules + weighted scoring + Strangler Fig
│   ├── security-baseline.md          # OWASP 2025, zero-trust, authN/Z, rate limiting, secrets, mTLS
│   ├── scaffolding-fastapi.md        # Python nine-file domain template
│   ├── scaffolding-nestjs.md         # Node module structure
│   ├── scaffolding-go.md             # Go hexagonal-per-context
│   ├── scaffolding-spring.md         # Java Clean Architecture × DDD
│   ├── llm-anti-patterns.md          # LLM failure modes + structural constraints + checklist
│   └── validation-and-observability.md
├── assets/templates/                 # files the skill emits into your project
│   ├── AGENTS.md.template
│   ├── ADR-0001-architecture-choice.md.template
│   ├── project-README.md.template
│   ├── docker-compose.yml.template
│   └── github-ci.yml.template
└── scripts/
    └── score_architecture.py         # weighted scoring + Monte Carlo (stdlib only)
```

## How the skill is organized (progressive disclosure)

Only `SKILL.md`'s name + description sit in the agent's context at all times. When a task
matches, the agent loads the `SKILL.md` body, and only then pulls in the specific
`references/` file it needs (e.g. the FastAPI scaffold or the security baseline). This keeps
the context small while making deep, framework-specific detail available on demand.

## Customize it

- **Change the defaults**: edit the thresholds and weights in `references/decision-matrix.md`
  and the matching scores in `scripts/score_architecture.py`.
- **Add a framework**: drop a `references/scaffolding-<framework>.md` and add a branch in
  `SKILL.md` Phase 3.
- **Tighten security to your org**: extend `references/security-baseline.md` and the
  `AGENTS.md` template with your compliance and platform conventions.

## Research basis

The skill operationalizes a four-pillar research report:
**(1)** architecture decision matrix (CNCF Annual Survey & State of Cloud Native 2025,
Wojciechowski's 2025 framework, Fowler/Newman); **(2)** security baseline (OWASP Top
10:2025, NIST SP 800-207/207A, the Auth0/Okta/Descope refresh-token-rotation consensus,
OPA/Casbin); **(3)** modularity & DDD (`zhanymkanov/fastapi-best-practices` / Netflix
Dispatch, Evans/Vernon, Bogard/Jovanović); **(4)** AI-generation suitability (Spracklen et
al., *We Have a Package for You!*, USENIX Security 2025; Veracode *2025 GenAI Code Security
Report*; Amazon Science CloudAPIBench).

See [CHANGELOG.md](CHANGELOG.md) for version history and [CONTRIBUTING.md](CONTRIBUTING.md)
to propose changes.

## License

[MIT](LICENSE).
