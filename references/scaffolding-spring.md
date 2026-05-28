# Scaffolding — Java / Spring Boot

Use when the chosen language is Java (typically a large enterprise / JVM shop). Clean
Architecture × DDD with one package per bounded context, boundaries enforceable at build
time via Spring Modulith or Java modules.

## Directory structure

```
src/main/java/com/company/app/
├── Application.java                 # @SpringBootApplication entrypoint
├── shared/                          # cross-context utilities
│   ├── domain/                      # base classes: AggregateRoot, DomainEvent, ValueObject
│   ├── infrastructure/
│   └── security/                    # filters, JWT, method-security config
├── customer/                        # bounded context
│   ├── domain/                      # entities, value objects, domain events, repo interfaces
│   ├── application/                 # use cases / application services
│   └── infrastructure/
│       ├── persistence/             # JPA repositories, migrations
│       ├── web/                     # @RestController
│       └── config/                  # @Configuration, beans
├── creditapplication/               # same four sub-folders
│   └── ...
└── card/
    └── ...
```

## Layer responsibilities & dependency direction

| Layer | Contains | Depends on |
|---|---|---|
| `domain/` | entities, value objects, aggregates, domain events, **repository interfaces** | nothing |
| `application/` | use cases / application services orchestrating the domain | `domain` |
| `infrastructure/persistence/` | JPA repository implementations | `domain` |
| `infrastructure/web/` | `@RestController`, request/response mapping | `application` |
| `infrastructure/config/` | `@Configuration`, bean wiring | as needed |

**Domain depends on nothing.** Application depends on Domain. Infrastructure depends on
Domain. Web depends on Application. Enforce with **Spring Modulith** (or Java 9 modules) so
the build fails on a forbidden import.

## DDD building blocks (Evans/Vernon)

Entities, Value Objects, **Aggregates with one Aggregate Root per consistency boundary**,
Domain Events, Repositories (interfaces in `domain`, implementations in `infrastructure`),
Domain Services, Application Services. **One Aggregate Root per write transaction** — do not
mutate two aggregates in one transaction; emit a domain event and let the other react.

## Generation order (mandatory)

```
domain (entities, VOs, repo interfaces, events) → application (use cases)
  → infrastructure/persistence (JPA impls) → infrastructure/web (controllers)
  → infrastructure/config (beans) → register
```

## Tooling / compatibility

| Tool | Purpose |
|---|---|
| `mvn compile` (or `gradle build`) | compile check |
| `spotless` + `checkstyle` | format + lint |
| Bean Validation (`jakarta.validation`) | request validation on DTOs |
| Spring Security | OIDC/JWT, method security, filter chain |
| Spring Modulith | build-time boundary enforcement |
| Flyway / Liquibase | migrations |
| `spotbugs` (+ find-sec-bugs) | static security analysis |
| JPA / Hibernate | parameterized queries by default |

## Spring-specific anti-patterns

- ❌ Anemic domain with all logic in services and no behavior on entities — push invariants
  into the aggregate.
- ❌ Exposing JPA entities directly from controllers — map to DTOs.
- ❌ Repository interfaces in `infrastructure` — they belong in `domain`.
- ❌ Mutating multiple aggregates in one transaction — one Aggregate Root per write.
- ❌ Field injection (`@Autowired` on fields) — prefer constructor injection.
- ❌ `@Transactional` on controllers — keep transactions in the application/service layer.
- ❌ Catch-all `catch (Exception e)` swallowing errors — handle specific exceptions; map to
  safe `@ResponseStatus` / `@ControllerAdvice` responses.
- ❌ Native deserialization of untrusted input (A08:2025) — avoid Java native
  serialization; validate any deserialized data.
