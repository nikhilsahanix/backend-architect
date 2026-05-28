# Scaffolding — Node / NestJS

Use when the chosen language is TypeScript. NestJS's module system maps cleanly onto
bounded contexts and supports a monorepo when selective extraction is needed.

## Directory structure (modular monolith → extraction-ready monorepo)

```
repo/
├── apps/
│   ├── api-gateway/                 # only when extracting services
│   ├── users-service/
│   ├── billing-service/
│   └── worker-email/
├── libs/
│   ├── config/
│   ├── logger/
│   ├── auth/                        # shared guards, decorators, strategies
│   ├── database/
│   └── contracts/                   # shared DTOs, events, interfaces (the contract surface)
├── apps/<service>/src/
│   ├── modules/
│   │   ├── users/
│   │   │   ├── users.module.ts      # wires controller + service + repository (DI)
│   │   │   ├── users.controller.ts  # HTTP only
│   │   │   ├── users.service.ts     # business logic
│   │   │   ├── users.repository.ts  # data access
│   │   │   ├── dto/                 # request/response DTOs (class-validator)
│   │   │   └── entities/            # ORM entities
│   │   └── billing/                 # same shape
│   ├── common/                      # filters, interceptors, pipes, guards
│   └── main.ts                      # bootstrap, global pipes/filters, OpenAPI
├── tools/
├── nest-cli.json
├── package.json
└── tsconfig.base.json
```

For a plain modular monolith (the common default), you can skip `apps/` and put `modules/`
directly under `src/`. Introduce the monorepo split only when Rule 4 fires.

## Module file responsibilities

| File | Responsibility |
|---|---|
| `*.module.ts` | DI wiring; declares providers, imports, exports — the single wire-up point |
| `*.controller.ts` | HTTP routes, status codes, guards via decorators |
| `*.service.ts` | business logic |
| `*.repository.ts` | data access (TypeORM/Prisma) |
| `dto/` | `class-validator`-decorated request/response shapes |
| `entities/` | ORM entities |

## Generation order (mandatory)

```
entities → dto → repository → service → controller → module (wire) → register in app
```

## Hard rules

- **Nothing in `libs/` may import from `apps/`.** Dependencies point inward only.
- Feature modules **export only what other modules need to inject** — keep the surface
  small.
- A `@Global()` `SharedModule` carries cross-cutting providers (logger, filters,
  interceptors) so you do not re-import them everywhere.
- Authorization via **Guards**; validation via a global `ValidationPipe` + `class-validator`
  DTOs; never trust an unvalidated body.
- Cross-service communication (in the monorepo) goes through `libs/contracts` — shared DTOs
  and event interfaces — so the compiler enforces the contract.

## Compatibility notes

| Package | Notes |
|---|---|
| NestJS | latest stable; use the official CLI to generate module skeletons |
| TypeScript | `strict: true` in `tsconfig.base.json` |
| class-validator + class-transformer | request validation; enable `whitelist` + `forbidNonWhitelisted` |
| TypeORM or Prisma | parameterized queries by default; never string-concatenate SQL |
| `@nestjs/jwt` + `passport` | OIDC/JWT; RS256; align with the security baseline |
| `@nestjs/throttler` | rate limiting (or push it to the gateway) |
| helmet | security headers |

## NestJS-specific anti-patterns

- ❌ Business logic in controllers — controllers only translate HTTP ↔ service calls.
- ❌ Circular module imports — extract the shared piece into a `libs/` package instead.
- ❌ Disabling `ValidationPipe` "to make it work" — fix the DTO.
- ❌ Storing tokens in `localStorage` on the frontend — HttpOnly cookies (baseline rule).
- ❌ `any` types crossing module boundaries — use the `libs/contracts` interfaces.
- ❌ Swallowing errors in a catch-all filter without typed handling — map specific
  exceptions to safe responses.
