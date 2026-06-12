# GiftWell Backend API

The AI gift-recommendation engine and REST API for GiftWell. Built with FastAPI,
SQLAlchemy (async), OpenAI (structured outputs), and FireCrawl.

The engine uses a **filter-then-curate** approach: candidate gifts are gathered
from one or more sources (the product catalog and/or live web search), then an
LLM selects, ranks, and writes a personalized reason for each — choosing only
from real candidates, never inventing products.

---

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env   # then fill in your values
```

### Environment variables (`.env`)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Async Postgres URL, e.g. `postgresql+asyncpg://USER:PASS@HOST:PORT/postgres` (use the Supabase **pooler** host for external access) |
| `JWT_SECRET` | Secret for signing JWTs |
| `JWT_EXPIRY_MINUTES` | Token lifetime (default 10080 = 7 days) |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | OpenAI auth + model (default `gpt-4o-mini`) |
| `FIRECRAWL_API_KEY` | FireCrawl auth for the web source |
| `WEB_SOURCE_MAX_RESULTS` / `WEB_SOURCE_TIMEOUT_SECONDS` | Web-source bounds |
| `RATE_LIMIT_ANON` / `RATE_LIMIT_AUTH` / `RATE_LIMIT_DEFAULT` | slowapi limits |

### Database + seed

```bash
alembic upgrade head          # create tables
python -m app.seed.loader     # load ~60 sample products (idempotent)
```

### Run

```bash
uvicorn app.main:app --reload
# Interactive OpenAPI docs: http://localhost:8000/docs
```

### Tests

```bash
pytest          # runs fully on in-memory SQLite; OpenAI + FireCrawl are mocked
```

---

## Auth

Custom JWT. Sign up or log in to receive an `access_token`, then send it as a
Bearer header on authenticated requests:

```
Authorization: Bearer <access_token>
```

Anonymous use is allowed for `POST /recommendations` and all `/products` reads.
`/me/*` and `/admin/*` require a token (admin routes require an admin account).

## Error envelope

All errors share one shape:

```json
{ "error": { "code": "http_404", "message": "product not found", "request_id": "a1b2c3" } }
```

Every response also carries an `x-request-id` header for log correlation.

## Rate limiting

`POST /recommendations` is limited per-caller: stricter for anonymous IPs
(`RATE_LIMIT_ANON`), looser for authenticated users (`RATE_LIMIT_AUTH`). Other
routes use `RATE_LIMIT_DEFAULT`. Exceeding a limit returns `429`.

---

## Endpoints

### `POST /auth/signup` → 201
```json
// request
{ "email": "ann@example.com", "password": "password123", "name": "Ann" }
// response
{ "access_token": "eyJ...", "token_type": "bearer" }
```

### `POST /auth/login` → 200
```json
// request
{ "email": "ann@example.com", "password": "password123" }
// response
{ "access_token": "eyJ...", "token_type": "bearer" }
```

### `GET /auth/me` → 200  (auth)
```json
{ "id": "uuid", "email": "ann@example.com", "name": "Ann", "is_admin": false }
```

### `POST /recommendations` → 200  (auth optional)
The core endpoint. `sources` selects candidate providers: `["catalog"]` (default),
`["web"]`, or `["catalog","web"]` (run concurrently and merged).

```json
// request
{
  "recipient_details": "My sister loves hiking, cozy coffee mornings, and journaling.",
  "occasion": "birthday",
  "relationship_type": "sibling",
  "budget_min_cents": 2000,
  "budget_max_cents": 7000,
  "vibes": ["cozy", "outdoorsy"],
  "count": 5,
  "sources": ["catalog", "web"]
}
```
```json
// response
{
  "search_id": "uuid",
  "request": { "...": "echo of the request" },
  "recommendations": [
    {
      "rank": 1,
      "reason": "She journals every morning, so this hand-stitched leather journal fits her ritual perfectly.",
      "product": {
        "id": "uuid",
        "name": "Leather Travel Journal",
        "description": "Refillable, hand-stitched leather cover.",
        "price_cents": 4500,
        "currency": "USD",
        "category": "stationery",
        "occasion_tags": ["birthday"],
        "recipient_tags": ["sibling"],
        "vibe_tags": ["thoughtful", "sentimental"],
        "image_url": "https://...",
        "product_url": "https://...",
        "retailer": "GiftWell Picks",
        "in_stock": true,
        "source": "catalog"
      }
    }
  ],
  "degraded": false
}
```
`degraded` is `true` when the LLM call failed and results fell back to the top
filtered candidates with a generic reason. `product.source` is `"catalog"` or
`"web"`. Authenticated calls persist the search to the user's history.

### `GET /products` → 200  (public)
Query params: `category`, `occasion`, `min_price_cents`, `max_price_cents`,
`q` (name search), `limit` (1–100, default 20), `offset`.
```json
{ "items": [ { "...": "ProductOut" } ], "limit": 20, "offset": 0 }
```

### `GET /products/{id}` → 200 / 404  (public)
Returns a single `ProductOut`.

### `GET /me/searches` → 200  (auth)
List of `{ "id", "input", "created_at" }`, newest first.

### `GET /me/searches/{id}` → 200 / 404  (auth)
A past search with its ranked recommendations:
```json
{
  "id": "uuid",
  "input": { "...": "the original request" },
  "created_at": "2026-06-12T10:00:00Z",
  "recommendations": [ { "rank": 1, "reason": "...", "product": { "...": "ProductOut" } } ]
}
```

### `GET /me/saved` → 200  (auth)
```json
[ { "id": "uuid", "created_at": "...", "product": { "...": "ProductOut" } } ]
```

### `POST /me/saved` → 201  (auth)
```json
// request
{ "product_id": "uuid" }
```
Returns the saved entry. Saving an already-saved product is idempotent.

### `DELETE /me/saved/{product_id}` → 204  (auth)

### Admin (auth + admin account)

> Promote a user to admin by setting `is_admin = true` on their `users` row
> (e.g. in the Supabase SQL editor) — there is no self-serve admin signup.

- `POST /admin/products` → 201 — create a product (`ProductCreate` body)
- `PATCH /admin/products/{id}` → 200 — partial update (`ProductUpdate` body)
- `DELETE /admin/products/{id}` → 204
- `POST /admin/products/import` → 201 — bulk create:
  ```json
  { "products": [ { "name": "...", "price_cents": 2000, "product_url": "...", "occasion_tags": ["birthday"] } ] }
  ```
  Returns `{ "created": <n> }`.

---

## Architecture notes

- **Candidate sources** implement a common `CandidateProvider` interface
  (`app/services/sources/`). `CatalogSource` queries Supabase; `WebSource` uses
  FireCrawl search + structured extract. Adding a new source is a drop-in.
- Recommended **web** products are upserted into the `products` table
  (`source="web"`, keyed by `product_url`) so history and saved-items work
  uniformly across sources.
- **Portable types:** UUIDs are stored as `String(36)` and tag arrays / search
  input as JSON, so the same models run on Postgres (prod) and SQLite (tests).
