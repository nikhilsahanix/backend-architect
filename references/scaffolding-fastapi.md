# Scaffolding — Python / FastAPI

The primary, most LLM-friendly scaffold. Based on `zhanymkanov/fastapi-best-practices`
(modeled on Netflix's Dispatch) and its `AGENTS.md`. Use this when the chosen language is
Python.

## Directory structure (domain-package layout)

Organize by **bounded context**, not by technical layer. Each domain is a package with the
**same nine files**.

```
fastapi-project/
├── alembic/                         # async migrations
├── src/
│   ├── auth/                        # bounded context (scaffold first)
│   │   ├── router.py                # FastAPI endpoints (HTTP only)
│   │   ├── schemas.py               # Pydantic v2 models (wire shape)
│   │   ├── models.py                # SQLAlchemy 2.0 ORM (DB shape)
│   │   ├── service.py               # business logic (no HTTP, no ORM session mgmt leaks)
│   │   ├── dependencies.py          # Depends() validators, principal extraction
│   │   ├── config.py                # AuthConfig(BaseSettings), env_prefix="AUTH_"
│   │   ├── constants.py             # ErrorCode enum, magic numbers
│   │   ├── exceptions.py            # AuthException subclasses
│   │   └── utils.py                 # pure helpers
│   ├── users/                       # (scaffold second) — same nine files
│   ├── <domain-1>/                  # each business domain the user named — same nine files
│   ├── aws/                         # external-service clients live in their own package
│   │   └── client.py
│   ├── config.py                    # global BaseSettings
│   ├── models.py                    # shared ORM/Pydantic base classes
│   ├── exceptions.py                # global exceptions
│   ├── database.py                  # async engine + async_sessionmaker
│   └── main.py                      # FastAPI() + lifespan; mount routers
├── tests/                           # pytest-asyncio + httpx ASGITransport
├── .env.example                     # documented env vars — NEVER a real .env
├── pyproject.toml                   # ruff config + pinned versions
├── docker-compose.yml
└── Dockerfile
```

## The nine-file template — responsibility per file

The filename is a **contract**. Keep each file to its single responsibility:

| File | Responsibility | Must NOT contain |
|---|---|---|
| `router.py` | HTTP endpoints, status codes, `Depends` wiring | business logic, raw SQL |
| `schemas.py` | Pydantic request/response models | ORM models, logic |
| `models.py` | SQLAlchemy ORM tables | Pydantic, HTTP |
| `service.py` | Business logic, orchestration | FastAPI imports, `Request` |
| `dependencies.py` | `Depends()` validators, principal extraction, ownership checks | endpoint definitions |
| `config.py` | `BaseSettings` subclass with `env_prefix` | logic |
| `constants.py` | enums, error codes, magic numbers | logic |
| `exceptions.py` | domain exception subclasses | logic |
| `utils.py` | pure, side-effect-free helpers | DB/HTTP access |

## Generation order (mandatory)

Per bounded context, generate in this exact sequence — it minimizes forward references:

```
models.py → schemas.py → service.py → dependencies.py → router.py → wire into main.py
```

Scaffold `auth/` first, then `users/`, then each business domain. Because every domain is
the same nine files, each new one is a copy-rename — keep them structurally identical.

## Import discipline

Verbatim rule from the reference AGENTS.md: cross-domain imports always use the **explicit
module name**, never a wildcard.

- ✅ `from src.auth import constants as auth_constants`
- ✅ `from src.auth import service as auth_service`
- ❌ `from src.auth import *`
- ❌ `from src.auth.service.user import ...` (no deep paths past 2 levels)

## Dependency direction

`Domain → (nothing)`, `Application → Domain`, `Infrastructure → Domain`, `Web → Application`.
In FastAPI terms: `router` may import `service`, `schemas`, `dependencies`; `service` may
import `models`, `schemas`, `constants`, `exceptions`, `utils`; `models` imports nothing
from siblings. **If you find yourself importing "upward," you are wrong.**

## Compatibility matrix (pin these; read before importing)

| Package | Version | Notes |
|---|---|---|
| Python | ≥ 3.11 | |
| FastAPI | ≥ 0.115 | |
| Pydantic | ≥ 2.7 | v2 API: `model_config`, `Annotated` validators |
| SQLAlchemy | 2.0 (async) | `async_sessionmaker`, `Mapped[...]`, `mapped_column` |
| Alembic | latest | async template |
| **PyJWT** | latest | **use PyJWT, NOT `python-jose`** |
| httpx | 0.27 | tests via `ASGITransport` |
| ruff | ≥ 0.6 | lint + format |
| argon2-cffi | latest | password hashing |
| uvicorn | latest | ASGI server |

Read this matrix before importing anything — it stops the model from reaching for
deprecated APIs (`from jose import jwt`, Pydantic v1 validators, sync SQLAlchemy sessions).

## FastAPI-specific anti-patterns (self-review every file)

- ❌ `requests.get(...)` or `time.sleep(...)` inside an `async def` — blocks the event
  loop. Use `httpx` async, `asyncio.sleep`, or `run_in_threadpool`.
- ❌ `from jose import jwt` — use `import jwt` (PyJWT).
- ❌ `Field(ge=18, default=None)` — contradictory constraint/default.
- ❌ `BackgroundTasks` for work that needs retries — use a real task queue (Celery/Arq).
- ❌ bare `except Exception:` around route bodies — catch specific exceptions.
- ❌ returning a Pydantic model **and** setting `response_model=` to that same class —
  redundant double-validation.
- ❌ `def endpoint(x=Depends(...))` — use `x: Annotated[T, Depends(...)]`.
- ❌ blocking ORM calls in async routes — use the async session throughout.

## Vertical-slice variant (when CQRS fits)

For CRUD/CQRS-heavy systems, take feature folders one step further: each *use case*
(e.g. `book_appointment/`) gets its own folder with request/handler/validator/endpoint/
response and **no shared Application layer**. Stronger isolation, even better for LLM
generation (each slice fits one prompt window), at the cost of mild duplication. Use it
when the domain is mostly independent CRUD operations.

## Minimal `main.py` shape

`main.py` creates the app with a `lifespan` (open/close the DB engine), applies global
middleware (CORS allow-list, correlation-ID, error handlers), mounts each domain's router
under a prefix, and exposes `/healthz`, `/readyz`, `/metrics`. Keep it thin — it wires,
it does not implement.
