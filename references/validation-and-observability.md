# Validation Gate & Observability Defaults

Referenced by `SKILL.md` Phases 6 and 7. The validation gate runs after scaffolding;
observability is baked in from day one.

## Part A — The post-generation validation gate

Run **in order, failing fast on the first error**. On failure, feed the exact error back to
the model for **one** repair attempt; if it fails a second time, surface to the user rather
than thrashing.

| Step | Purpose | Python | TypeScript/Node | Go | Java/Spring |
|---|---|---|---|---|---|
| 1. Syntax/compile | does it parse/build | `python -m py_compile` | `tsc --noEmit` | `go build ./...` | `mvn compile` |
| 2. Lint + format | style, obvious bugs | `ruff check --fix` + `ruff format` | `eslint` + `prettier` | `golangci-lint run` | `spotless` + `checkstyle` |
| 3. Type check | strict typing | `mypy --strict` | `tsc --strict` | `staticcheck ./...` | (compiler) |
| 4. **Package existence** | catch hallucinated deps | resolve every import vs PyPI / `pip-audit` | resolve vs npm / `npm ls` | `go mod verify` | resolve vs Maven Central |
| 5. Deps direction + tests | no upward imports; behavior | `import-linter` + `pytest -x` | `dependency-cruiser` + `jest` | `go test ./...` (+ arch test) | ArchUnit + `mvn test` |
| 6. Security scan | code-level vulns | `semgrep` + `bandit` | `semgrep` + `eslint-plugin-security` | `gosec` | `spotbugs` + find-sec-bugs |
| 7. Secrets scan | no committed secrets | `gitleaks detect` | `gitleaks detect` | `gitleaks detect` | `gitleaks detect` |

**Step 4 is the most important LLM-specific check.** It catches package hallucination /
"slopsquatting" — the single most common scaffolding failure. Never skip it. Confirm each
imported package both *exists* and *matches the pinned compatibility matrix* in the relevant
`scaffolding-*.md`.

### Dependency-direction enforcement

- Python: configure `import-linter` with layered contracts (`domain` cannot import
  `application`/`web`, etc.).
- Node: `dependency-cruiser` rules forbidding `libs/` → `apps/` and upward module imports.
- Go: an architecture test (or `go-arch-lint`) asserting `domain` imports nothing internal.
- Java: ArchUnit rules mirroring the layer table, or Spring Modulith verification.

These turn the "single dependency direction" rule from a guideline into a test that fails
the build.

## Part B — Observability defaults (bake in from day one)

Do not retrofit observability — scaffold it with the project.

- **OpenTelemetry** traces + metrics + logs from the first commit. Instrument the HTTP
  layer and the DB layer; export to an OTel collector (included in the compose template).
- **Health endpoints**:
  - `/healthz` — liveness (process is up).
  - `/readyz` — readiness (DB/cache reachable, ready for traffic).
- **`/metrics`** — Prometheus scrape endpoint.
- **Correlation-ID middleware** — generate or propagate `traceparent`; attach the
  correlation ID to every structured log line so a request can be traced end-to-end.
- **Structured JSON logging** — one event per line, with correlation ID, never raw PII or
  secrets.

### Alerting defaults

- Alert when the **auth-failure rate exceeds ~0.5%/hour** (signals credential stuffing).
- Alert on elevated 5xx rate and on p95 latency breaching the budget the user gave in
  intake.
- Ship logs to a SIEM where one exists (A09:2025).

## Part C — What "done" looks like

A scaffold is finished when:
1. All seven validation steps pass (or the one allowed repair fixed them).
2. Health/readiness/metrics endpoints respond.
3. The five documentation artifacts (Phase 7) exist and their env vars agree across
   code, `.env.example`, `docker-compose.yml`, and the README.
4. `docker-compose up` brings up the app + Postgres + Redis + OPA sidecar + OTel collector
   and the app reports ready.
