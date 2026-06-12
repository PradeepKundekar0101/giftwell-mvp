# GiftWell MVP — Design Spec

**Date:** 2026-06-12
**Status:** Approved (pending final spec review)

## Overview

GiftWell is a curated personal gifting service. This MVP builds an AI-powered
gift recommendation engine and the API/app layer around it. A user provides a
recipient profile (details, occasion, budget, relationship, vibe descriptors)
and receives a set of curated gift recommendations drawn from a product catalog,
each with a personalized reason.

Users can use the app without logging in. Logging in lets them save searches and
products.

## Scope & Sequencing

The system has three related-but-separable subsystems. They are built in phases,
each with its own spec → plan → implementation cycle:

1. **Phase 1 (this spec's focus): Backend recommendation engine + REST API**
   — FastAPI, OpenAI, Supabase Postgres, custom JWT auth, catalog, rate
   limiting, logging, docs. Unblocks everything else.
2. **Phase 2: Member-facing web app** — Next.js (gift-finder form → results →
   optional save). Specced later.
3. **Phase 3: Admin panel** — Next.js `/admin` route for catalog management.
   Specced later. (Admin *API* endpoints are part of Phase 1.)

## Repository Layout

```
GiftWell/
├── backend/     # FastAPI — recommendation engine + REST API (Phase 1)
└── frontend/    # Next.js — member app + /admin route (Phases 2 & 3)
```

The admin panel is an `/admin` route inside the Next.js app, not a separate
deployment — simpler for an MVP, shares the same auth system.

## Key Decisions

- **Build order:** Backend API first.
- **AI grounding:** Filter-then-curate. Code filters the catalog to candidates;
  the LLM selects/ranks/explains from those candidates only. No hallucinated
  products.
- **Catalog data:** Generate ~50–100 realistic seed products. Client's real
  catalog swapped in later via admin import.
- **Auth:** Custom JWT in FastAPI (bcrypt passwords, FastAPI-issued/verified
  JWTs). Supabase is used purely as the Postgres database.
- **DB access:** SQLAlchemy 2.0 async + asyncpg (not `supabase-py`) for flexible
  relational queries and no auth/vendor lock-in. Alembic for migrations.
- **LLM:** OpenAI SDK with structured outputs (JSON schema). Default model
  `gpt-4o-mini` (configurable).
- **Anonymous searches** are still logged (nullable `user_id`) for analytics;
  only logged-in users can retrieve their history.
- **Future-proofing for web recommendations (FireCrawl):** the recommendation
  flow sources candidates through a `CandidateProvider` interface, not direct
  table access. See "Extensibility" below. Out of MVP scope — no FireCrawl code
  now.

## Backend Stack

- FastAPI + Pydantic v2, Python 3.11+
- Supabase Postgres via SQLAlchemy 2.0 (async) + asyncpg; Alembic migrations
- OpenAI SDK, structured outputs, default `gpt-4o-mini`
- slowapi for rate limiting
- Structured logging with per-request request IDs
- Centralized exception handlers with a consistent JSON error envelope
- pytest + httpx for tests (OpenAI mocked)

## Data Model (Postgres)

- **products** — `id (uuid), name, description, price_cents (int), currency,
  category, occasion_tags (text[]), recipient_tags (text[]), vibe_tags (text[]),
  image_url, product_url, retailer, source (default 'catalog'), in_stock (bool),
  created_at, updated_at`
- **users** — `id (uuid), email (unique), password_hash, name, is_admin (bool,
  default false), created_at`
- **searches** — `id (uuid), user_id (uuid, nullable FK→users), input (jsonb),
  created_at` — every search logged; logged-in users own theirs
- **recommendations** — `id (uuid), search_id (FK→searches), product_id
  (FK→products), rank (int), reason (text), created_at`
- **saved_products** — `id (uuid), user_id (FK→users), product_id (FK→products),
  created_at`, unique(`user_id`, `product_id`)

## Recommendation Flow (filter-then-curate)

1. **Validate** input (Pydantic): recipient details (free text), occasion,
   `budget_min`/`budget_max` (cents), relationship type, vibe descriptors
   (list), desired count (default 5).
2. **Filter** via `CandidateProvider` (MVP: `CatalogSource`, SQL): price within
   budget, tag overlap on occasion/recipient/vibe, `in_stock = true` → up to ~30
   candidates.
3. **Fallback (sparse candidates):** progressively relax filters — widen budget
   (e.g. ±25%), then drop vibe tags, then drop occasion — so results are never
   empty.
4. **Curate:** send recipient profile + candidate list (id, name, description,
   price, tags) to the LLM. It selects the best K, ranks them, and writes a 1–2
   sentence personalized reason per gift. Structured output schema:
   `{ recommendations: [{ product_id, reason }] }`.
5. **Validate** LLM output against candidate IDs; drop any hallucinated IDs;
   join surviving IDs back to full product rows in rank order.
6. **Persist** the search and recommendations (nullable `user_id`).
7. **AI-failure fallback:** if the OpenAI call errors/times out, log it and
   return the top filtered candidates with a generic reason, so the API still
   responds with HTTP 200 and a degraded-but-useful result.

## Prompt Architecture

A modular `services/ai/prompts` module:

- **System prompt:** GiftWell curator persona, tone, and hard rules —
  recommend only from the provided candidate list; respect the budget; tie each
  pick to the recipient's stated interests/relationship/vibe; never invent
  product facts; output only via the provided schema.
- **User message:** templated, carrying the structured recipient profile and the
  candidate products.
- **Structured output** JSON schema enforced by the OpenAI SDK.

## API Surface

**Auth**
- `POST /auth/signup` — email, password, name → user + JWT
- `POST /auth/login` — email, password → JWT
- `GET /auth/me` — current user (auth required)

**Core**
- `POST /recommendations` — body: recipient profile, occasion, budget range,
  relationship, vibes, count. Works anonymously. Persists to history if authed.
  Returns the curated list (full product fields + reason + rank) plus an echo of
  inputs and a `search_id`.

**Catalog (public)**
- `GET /products` — filter (category, occasion, price range, query) + pagination
- `GET /products/{id}`

**Member (auth required)**
- `GET /me/searches` — search history
- `GET /me/searches/{id}` — a past recommendation set
- `GET /me/saved` — saved products
- `POST /me/saved` — save a product (`product_id`)
- `DELETE /me/saved/{product_id}` — unsave

**Admin (admin role required)**
- `POST /products`, `PATCH /products/{id}`, `DELETE /products/{id}`
- `POST /products/import` — bulk CSV/JSON import

## Cross-Cutting Concerns

- **Auth dependencies:** `get_current_user` (required), `get_optional_user`
  (anonymous-friendly, used by `/recommendations`), `require_admin`.
- **Rate limiting (slowapi):** stricter per-IP limit on `/recommendations` for
  anonymous, looser for authenticated; sane global defaults. Configurable.
- **Config:** `pydantic-settings` + `.env`: `OPENAI_API_KEY`, `OPENAI_MODEL`,
  `DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRY_MINUTES`, rate-limit values.
  `.env.example` committed.
- **Seed data:** ~50–100 realistic gift products spanning categories, occasions,
  recipient types, vibes, and price points, via a seed script.
- **Error envelope:** consistent JSON shape, e.g.
  `{ "error": { "code": "...", "message": "...", "request_id": "..." } }`.
- **Logging:** structured, per-request request ID propagated to logs and error
  responses.
- **Docs:** auto OpenAPI at `/docs` plus a hand-written `backend/README.md`
  integration guide for frontend developers (endpoints, payloads, auth flow,
  examples).

## Extensibility — Web Recommendations (FireCrawl, future)

The recommendation flow depends on a `CandidateProvider` interface, not on the
`products` table directly:

```
CandidateProvider.get_candidates(filters) -> list[NormalizedProduct]
```

- MVP ships one implementation: `CatalogSource` (SQL over Supabase).
- A future `WebSource` (FireCrawl scrape → normalize into the same
  `NormalizedProduct` shape) plugs in behind the same interface; the curate step
  is unchanged.
- Products/results carry a `source` field (`"catalog"` | `"web"`) so mixed
  results stay distinguishable.

No FireCrawl code is written in this MVP — this is purely a boundary so it
becomes a drop-in addition rather than a refactor.

## Backend Project Structure

```
backend/
├── app/
│   ├── main.py            # app, middleware, router registration
│   ├── config.py          # pydantic-settings
│   ├── db/                # async engine/session, SQLAlchemy models
│   ├── schemas/           # Pydantic request/response models
│   ├── api/               # routers: auth, recommendations, products, me, admin
│   ├── services/          # recommendation_service, catalog/CandidateProvider,
│   │                      #   ai/ (openai client + prompts)
│   ├── core/              # security (jwt/bcrypt), rate_limit, logging, errors
│   └── seed/              # seed data + loader script
├── migrations/            # Alembic
├── tests/                 # pytest + httpx (OpenAI mocked)
├── pyproject.toml
├── .env.example
└── README.md              # API integration guide
```

## Testing Strategy

- Unit: candidate filtering + fallback relaxation logic; LLM-output validation
  (hallucinated-ID rejection); JWT/password security helpers.
- Integration (httpx + mocked OpenAI): auth flow, `/recommendations` (anonymous
  and authed, including AI-failure fallback), catalog filtering, saved/history
  endpoints, admin authorization gates.

## Out of Scope (MVP)

- FireCrawl / web scraping implementation (interface only).
- Embedding/vector search.
- OAuth / social login / password reset emails.
- Payments / checkout.
- Frontend and admin UI (Phases 2 & 3, separate specs).
