# LLM Anti-Patterns & Structural Constraints

Why this file exists: when LLMs scaffold backends, they fail in **predictable** ways. This
reference lists those failures and the **structural constraints** that prevent them. Apply
the constraints while scaffolding (`SKILL.md` Phase 4) and use the checklist to self-review
every file before validation (Phase 6).

The constraints are derived from `zhanymkanov/fastapi-best-practices/AGENTS.md`, the 2025
USENIX study *We Have a Package for You!* (Spracklen et al., 576k samples, 16 LLMs),
Veracode's *2025 GenAI Code Security Report*, Amazon Science's CloudAPIBench, and
practitioner guides (Derg, Osmani, Willison).

## How LLM scaffolding fails (the seven axes)

1. **Package hallucination** — inventing non-existent packages. Commercial models ~5.2%,
   open-source ~21.7%; by language Python ~15.8%, JavaScript ~21.3%. This creates a
   "slopsquatting" attack surface where an attacker registers the hallucinated name.
2. **Low-frequency API hallucination** — models are fine on popular APIs but break on
   rarely-used ones; retrieval of docs only partially helps and can hurt the common case.
3. **Security defects at scale** — Veracode found LLMs introduced an OWASP-Top-10
   vulnerability in **45% of test cases**.
4. **Coherence collapse past ~600–800 lines per file** — the more a model must juggle in
   one file, the higher its hallucination rate.
5. **DI wiring breakage** — generating a service that injects a repository whose interface
   was renamed two files ago; circular imports across domain folders.
6. **Configuration drift** — env-var names diverge between code, `docker-compose`, and the
   README.
7. **Insecure defaults** — blanket `except Exception`, raw SQL via f-strings,
   `localStorage` for tokens, missing CORS allow-list.

## The structural constraints (apply while generating)

1. **One package per bounded context, identical file template across every domain.** The
   template is itself a prompt: once the model has written `auth/router.py`, it can predict
   `posts/router.py`. Sameness is a feature.
2. **File-size budget: soft ≤ 400 lines, hard ≤ 800.** Past the hard cap, split by use
   case (vertical slice). Files that fit fully in the attention window hallucinate far less.
3. **Explicit, named cross-domain imports only.** No wildcards, no deep paths.
   `from src.auth import service as auth_service` — never `from src.auth.service.user import …`.
4. **Single dependency direction.** Domain → nothing. Application → Domain. Infrastructure →
   Domain. Web → Application. "If you are importing upward, you are wrong."
5. **Per-domain settings with explicit env prefixes** (`AUTH_`, `POSTS_`). Removes the
   temptation to grow a god-config and kills config drift.
6. **Pinned versions + a compatibility matrix the agent reads before importing** (see each
   framework reference). Stops deprecated-API hallucination.
7. **Single responsibility per file, matching the filename.** `router`=HTTP, `service`=logic,
   `models`=ORM, `schemas`=DTO. The filename is a contract.
8. **Fixed generation order** (per framework reference). Always shape data first, logic
   next, transport last — the order with the fewest forward references.
9. **Post-generation validation gate** (Phase 6). Lint, type-check, **package-existence
   check**, dependency-direction check, security scan, secrets scan. Failures round-trip to
   the model once.
10. **One DI wire-up file per module** (`dependencies.py` / `module.ts` / `module.go` /
    `@Configuration`). Centralizing wiring prevents the renamed-interface class of bug.

## Patterns ranked by LLM self-consistency

When you have a choice, prefer the layouts the model generates most reliably:

1. **Feature/domain folders with a fixed file template** — highest. Each feature is a
   copy-rename of an existing one.
2. **Vertical slice** — very high, even better for CRUD; each slice fits one prompt window.
3. **Hexagonal/ports-and-adapters per context** — high; explicit interfaces help, at the
   cost of boilerplate.
4. **Classic layered (controllers/services/models at the top level)** — low; the model
   loses context jumping between sibling top-level folders. **Avoid.**
5. **Microservices monorepo** — high *per service*, but the agent must respect a shared
   `libs/contracts` package for cross-service types.
6. **Microservices polyrepo** — lowest; without cross-repo context the model guesses
   constantly.

## Self-review checklist (run against every generated file)

Cross-cutting (all languages):
- [ ] File under 400 lines (split if not).
- [ ] Only explicit, named imports; no wildcards; no paths deeper than 2 levels.
- [ ] No upward imports (dependency direction respected).
- [ ] Single responsibility matching the filename.
- [ ] Every imported package exists and is in the pinned compatibility matrix.
- [ ] No bare `except Exception` / `catch (Exception)` around request handlers.
- [ ] No secrets, tokens, or credentials in code; env vars match `.env.example` and
      `docker-compose`.
- [ ] Parameterized queries only — no string-built SQL.
- [ ] Request bodies and queries validated.
- [ ] Tokens never placed in `localStorage`.

Python/FastAPI extras: no `requests.get`/`time.sleep` in `async def`; `import jwt` (PyJWT)
not `from jose import jwt`; `Annotated[T, Depends(...)]` not default-arg `Depends()`; no
contradictory `Field(ge=…, default=None)`; no `response_model=` duplicating a returned
model; `BackgroundTasks` not used where retries are needed.

See each `scaffolding-*.md` for the framework-specific anti-pattern list.
