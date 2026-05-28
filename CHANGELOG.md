# Changelog

All notable changes to this skill are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/), and this project adheres to
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.0] — 2026-05-29

### Added
- Initial release of the **backend-architect** skill.
- Seven-phase workflow in `SKILL.md`: intake interview → architecture decision →
  language selection → scaffolding → security defaults → validation → documentation.
- `references/decision-matrix.md`: deterministic threshold rules (6 rules), weighted
  scoring model, Monte-Carlo probabilistic interpretation, and the Strangler Fig
  extraction pattern.
- `references/security-baseline.md`: always-on baseline aligned to OWASP Top 10:2025 and
  NIST SP 800-207/207A — OIDC + rotating JWT refresh tokens with reuse detection, layered
  RBAC/ABAC via OPA/Casbin, gateway rate limiting, secrets + mTLS, defense in depth.
- Framework scaffolding references for FastAPI (the nine-file domain template), NestJS, Go
  (hexagonal-per-context), and Spring Boot (Clean Architecture × DDD), each with a pinned
  compatibility matrix and an anti-pattern list.
- `references/llm-anti-patterns.md`: the seven LLM scaffolding failure modes and the
  structural constraints that prevent them, with a self-review checklist.
- `references/validation-and-observability.md`: the post-generation validation gate
  (including the package-existence check for hallucinated dependencies) and observability
  defaults.
- `scripts/score_architecture.py`: dependency-free weighted scorer with Monte-Carlo band
  distribution and a "talk to a human" flag for close calls. Supports `--json`.
- Project templates in `assets/templates/`: `AGENTS.md`, ADR, project README,
  `docker-compose.yml` (app + Postgres + Redis + OPA + OTel collector), and a GitHub
  Actions CI workflow (lint, type, test, audit, semgrep, gitleaks, SBOM).
- GitHub repository scaffolding: README with installation across Claude Code / any agent /
  `npx skills` / Claude.ai / API, plus LICENSE, CONTRIBUTING, and this changelog.

[Unreleased]: https://github.com/nikhilsahanix/backend-architect/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/nikhilsahanix/backend-architect/releases/tag/v1.0.0
