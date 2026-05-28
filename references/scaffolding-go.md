# Scaffolding — Go

Use when the chosen language is Go (typically for p95 < 50 ms or systems-level work).
Combines the Go Standard Project Layout with Clean Architecture / hexagonal per bounded
context.

## Directory structure

```
myapp/
├── cmd/
│   └── api/
│       └── main.go                  # entrypoint: build deps, start server
├── internal/                        # NOT importable by other modules — your app code
│   ├── auth/                        # bounded context (hexagonal)
│   │   ├── domain/                  # entities, value objects, port interfaces
│   │   │   ├── user.go
│   │   │   └── repository.go        # interface (a driven port)
│   │   ├── application/             # use cases (the driver ports inward)
│   │   │   └── login.go
│   │   ├── adapter/
│   │   │   ├── http/                # primary adapter (driving)
│   │   │   │   └── handler.go
│   │   │   └── postgres/            # secondary adapter (driven)
│   │   │       └── repository.go    # implements domain.Repository
│   │   └── module.go                # DI wire-up for this context
│   ├── users/                       # same hexagonal layout
│   └── shared/
│       ├── middleware/              # auth, rate limit, correlation ID
│       └── config/
├── pkg/                             # importable by others — use rarely
├── api/
│   └── openapi.yaml
├── migrations/
├── go.mod
└── go.sum
```

## Hexagonal layers per context

| Layer | Contains | Depends on |
|---|---|---|
| `domain/` | entities, value objects, **port interfaces** | nothing |
| `application/` | use cases that orchestrate domain + ports | `domain` |
| `adapter/http/` | HTTP handlers (primary/driving adapter) | `application` |
| `adapter/postgres/` | repository implementations (secondary/driven adapter) | `domain` |
| `module.go` | constructs and wires the above (DI) | all of the above |

**Domain depends on nothing.** Interfaces are defined in `domain`; implementations live in
`adapter`. This is the inversion that makes the context testable and swappable.

## Generation order (mandatory)

```
domain entities + port interfaces → application use cases
  → adapter/postgres (implements ports) → adapter/http (handlers)
  → module.go (wire) → register in cmd/api/main.go
```

## Go conventions (community-standard)

- **Shallow nesting** — ≤ 2 levels deep inside a domain.
- **Descriptive package names** — never `utils`, `helpers`, or `common` as a dumping
  ground; name packages for what they do (`auth`, `billing`, `middleware`).
- **`internal/` for everything** not deliberately designed as a reusable library; `pkg/`
  only for genuinely shared, externally-importable code.
- Errors are values — wrap with `fmt.Errorf("...: %w", err)`; never ignore an `err`.
- Use `context.Context` as the first parameter on anything doing I/O.

## Compatibility / tooling

| Tool | Purpose |
|---|---|
| `go build` | compile check |
| `golangci-lint` | lint aggregator |
| `staticcheck` | deeper static analysis |
| `gosec` | security scanner |
| `go test ./...` | tests |
| `go-playground/validator` | request validation |
| `golang-migrate` | migrations |

Pin the Go version in `go.mod`; pin dependency versions and run `go mod verify`.

## Go-specific anti-patterns

- ❌ Ignoring errors (`_ = doThing()`) on anything that can fail meaningfully.
- ❌ Defining repository interfaces in the adapter package — they belong in `domain`.
- ❌ Importing an adapter from the domain (upward dependency) — invert it.
- ❌ A god `utils` package — name packages by responsibility.
- ❌ Blocking the request goroutine on unbounded work — use timeouts via `context`.
- ❌ Building SQL with string concatenation — use parameterized queries / a query builder.
- ❌ Panicking in request handlers — return typed errors mapped to safe HTTP responses.
