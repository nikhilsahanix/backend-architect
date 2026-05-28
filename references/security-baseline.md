# Security Baseline — Always-On Defaults

This is the full security baseline referenced by `SKILL.md` Phase 5. Everything here is
**applied by default** when scaffolding a backend — the user does not have to ask for it.
It is aligned to **OWASP Top 10:2025** (finalized January 2026) and **NIST SP 800-207 /
800-207A** zero-trust.

This is defensive security guidance for building secure systems. It never includes attack
tooling — only the controls a backend should ship with.

## Table of contents
1. [Zero-trust posture (NIST SP 800-207)](#1-zero-trust-posture)
2. [OWASP Top 10:2025 — defenses by layer](#2-owasp-top-102025--mandatory-defenses)
3. [Authentication](#3-authentication)
4. [Authorization](#4-authorization)
5. [API gateway: rate limiting & throttling](#5-api-gateway-rate-limiting--throttling)
6. [Secrets, mTLS, and defense in depth](#6-secrets-mtls-and-defense-in-depth)
7. [The default secure stack to scaffold](#7-the-default-secure-stack)

---

## 1. Zero-trust posture

Apply the seven core tenets of NIST SP 800-207:

1. All data sources and computing services are resources.
2. Secure all communication regardless of network location.
3. Grant access per-session.
4. Determine access by dynamic policy (identity, device, context).
5. Measure and enforce the integrity/security posture of assets.
6. Authenticate and authorize **dynamically and strictly before** every access.
7. Collect telemetry to continuously improve posture.

SP 800-207A maps these onto cloud-native runtimes with API gateways, sidecar proxies, and
**SPIFFE workload identities** — that is the implementation pattern to generate when the
target is k8s.

---

## 2. OWASP Top 10:2025 — mandatory defenses

The 2025 list (final January 2026). For each category, apply the default at the framework
layer.

| Code | Category | Default to apply |
|---|---|---|
| **A01:2025** | Broken Access Control *(now includes SSRF)* | Deny-by-default policy engine (OPA/Casbin) at middleware; record-ownership checks in the service layer; egress allow-list to stop SSRF |
| **A02:2025** | Security Misconfiguration *(up to #2)* | Disable debug & `/docs` outside `local`/`staging`; strict CORS allow-list; IaC scanning in CI |
| **A03:2025** | Software Supply Chain Failures *(NEW)* | SBOM (CycloneDX/SPDX); Dependabot/Renovate; signed artifacts (Sigstore); pinned versions |
| **A04:2025** | Cryptographic Failures | TLS 1.3 mandatory; AES-GCM at rest; argon2id/bcrypt for passwords; no custom crypto |
| **A05:2025** | Injection | Parameterized queries enforced by the ORM (SQLAlchemy 2.0 / TypeORM / JPA); validate input with Pydantic/Zod/Bean Validation |
| **A06:2025** | Insecure Design | A threat-model note per bounded context; rate-limit auth endpoints; abuse-case tests |
| **A07:2025** | Authentication Failures | OIDC; MFA on sensitive flows; refresh-token rotation with reuse detection |
| **A08:2025** | Software or Data Integrity Failures | Signed CI artifacts; verified deserialization; **no `pickle` / Java native serialization on untrusted input** |
| **A09:2025** | Security Logging & Alerting Failures | Structured JSON logs; correlation IDs; alert on auth-failure rate; SIEM ingest |
| **A10:2025** | Mishandling of Exceptional Conditions *(NEW)* | Catch *specific* exceptions; never `except Exception` around route bodies; safe error responses; circuit breakers |

Key 2025 changes to know: A03 (supply chain) and A10 (exceptional conditions) are **new**;
SSRF folded into A01; security misconfiguration rose to #2.

---

## 3. Authentication

Standardize on **OIDC**:
- **PKCE + Authorization Code Flow** for browser/SPA and mobile clients.
- **Authorization Code Flow** for server-rendered apps.
- **Client Credentials** for service-to-service.

Tokens:
- **Access tokens**: short-lived (~15 minutes), **RS256-signed** JWTs (RS256 over HS256 for
  multi-audience scenarios), audience-scoped.
- **Refresh tokens**: long-lived (≤30 days), **single-use, rotated on every refresh**, with
  **reuse-detection token families** — on detected reuse, invalidate the *entire family*
  and force re-authentication. This is the Auth0 / Okta / Descope / Frontegg consensus
  pattern.
- **Storage**: refresh tokens in **HttpOnly, Secure, SameSite=Strict cookies. Never
  `localStorage`** (it is readable by any XSS).
- Hash passwords with **argon2id** (or bcrypt); never store or log raw credentials.

---

## 4. Authorization

Layered, deny-by-default:

1. **Coarse RBAC at middleware** — roles decoded from JWT claims, gate broad access.
2. **Fine-grained ABAC/ReBAC** — choose the engine:
   - **OPA (Rego)** — when policy spans services or must change without redeploying. CNCF
     Graduated; the de-facto cross-language choice. Run it as a sidecar.
   - **Casbin** — when the policy model is fixed (a PERM RBAC/ABAC model) and embedded in a
     single service. Lighter, library-level, available in Go/Java/Node/Python.
3. **Record-level checks in the service layer** — the canonical pattern
   `creator_id == current_user.id` (FastAPI's `valid_owned_post`). Authorization that
   depends on *which* record is being touched belongs here, not in middleware.

**Decoupling rule**: auth/z lives in middleware and dependency injection (FastAPI
`Depends`, NestJS Guards, Spring Security filters, Go middleware chains). Business code
receives a **validated principal**, never raw tokens.

> Note on OPA stewardship: Apple acqui-hired the OPA creators and several Styra team members
> in August 2025. OPA itself remains a CNCF Graduated project with unchanged governance and
> continues to accept community contributions; commercial Styra products continue
> separately. Recommend OPA without hesitation.

---

## 5. API gateway: rate limiting & throttling

Default to a **token-bucket limiter at the gateway** (AWS API Gateway, Kong, Envoy/Istio
local-ratelimit, or NGINX `limit_req` as a leaky-bucket variant). Apply tiered rules:

- **Global per-IP cap** (DDoS shield), e.g. ~1k req/s/IP.
- **Per-API-key plan**: a documented steady rate + burst (e.g. 100/s steady, 200 burst —
  the Stripe/GitHub style).
- **Per-endpoint tightening** on `/login`, `/signup`, `/password-reset`, `/search`, and
  expensive POSTs. Add CAPTCHA on `/login` if the auth-failure rate climbs.
- Always return **HTTP 429** with **`Retry-After`** and the IETF-draft `RateLimit` /
  `RateLimit-Policy` headers.
- Separate priority queues for auth and webhooks (à la Kubernetes API Priority and
  Fairness) so they survive spikes.

---

## 6. Secrets, mTLS, and defense in depth

**Secrets**
- HashiCorp **Vault** with KV v2 + dynamic DB credentials, or cloud KMS for envelope
  encryption.
- In k8s: seal secrets with **sealed-secrets** or **SOPS**.
- **Never commit secrets.** Enforce with **`gitleaks`** (or GitGuardian) in pre-commit
  *and* CI gates.

**mTLS**
- **Istio/Linkerd in STRICT mode** at the mesh level.
- Certificates from **cert-manager** backed by **Vault PKI**, with **≤24 h lifetimes** and
  auto-rotation, using **SPIFFE** workload identities.
- Put the Vault listener itself behind mTLS with ingress passthrough.

**Defense in depth (the layers, outside-in)**
```
WAF (Cloudflare/AppTrana)
  → API gateway        (authN + throttling)
    → service mesh      (mTLS + workload identity)
      → app middleware  (RBAC/ABAC, deny-by-default)
        → service layer (record-ownership checks)
          → database    (row-level security where supported)
```

No single layer is trusted to be sufficient; each assumes the one in front of it may fail.

---

## 7. The default secure stack

When scaffolding, wire these in by default unless the user opts out:

- **Transport**: TLS 1.3 only, HSTS, strict CSP, CORS allow-list.
- **Identity**: OIDC + PKCE, RS256 JWT (~15 min), rotating single-use refresh tokens with
  family reuse-detection, HttpOnly/Secure/SameSite=Strict cookies.
- **Policy**: OPA sidecar in `docker-compose` for dev (or Casbin in-process if no mesh),
  deny-by-default, record-ownership checks in services.
- **Validation**: framework-native request validation on every body and query.
- **Rate limiting**: gateway token bucket; tightened auth endpoints; `429` + `Retry-After`.
- **Secrets**: Vault/KMS reference, `.env.example` (never a real `.env`), `gitleaks`
  pre-commit + CI.
- **Errors**: specific-exception handlers, safe responses, no stack traces in prod.
- **Supply chain**: pinned versions, SBOM, Dependabot/Renovate, `pip-audit`/`npm audit`,
  Sigstore signing in CI.
- **Logging**: structured JSON with correlation IDs; alert when auth-failure rate exceeds
  ~0.5%/hour.
