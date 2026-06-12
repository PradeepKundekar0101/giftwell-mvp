# GiftWell Backend (Phase 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the GiftWell FastAPI backend — an AI gift-recommendation engine over a Supabase Postgres catalog plus FireCrawl web search, with custom-JWT auth, member history/saved items, an admin catalog API, rate limiting, logging, and docs.

**Architecture:** Filter-then-curate. Pluggable `CandidateProvider`s (`CatalogSource` over SQL, `WebSource` over FireCrawl) gather candidates; an OpenAI curator selects/ranks/explains from those candidates only (no hallucinated products). Custom JWT auth; anonymous use allowed, login persists searches and saved products. Async SQLAlchemy throughout.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0 async (asyncpg in prod, aiosqlite in tests), Alembic, OpenAI SDK (JSON-schema structured output), firecrawl-py, slowapi, PyJWT, bcrypt, pytest + pytest-asyncio + httpx.

**Portability note:** Models use portable column types (UUIDs as `String(36)`, tag arrays and search input as SQLAlchemy `JSON`). Tag-overlap filtering runs in Python (catalog is ~100 items), so no Postgres-specific operators are used. Production uses Postgres; the test suite uses in-memory SQLite with identical code.

---

## File Structure

```
backend/
├── pyproject.toml                     # deps + pytest config
├── .env.example                       # documented env vars
├── README.md                          # API integration guide (Task 18)
├── alembic.ini                        # Alembic config (Task 16)
├── migrations/                        # Alembic env + versions (Task 16)
├── app/
│   ├── __init__.py
│   ├── main.py                        # app factory, middleware, routers (Task 17)
│   ├── config.py                      # pydantic-settings (Task 1)
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py                    # DeclarativeBase (Task 2)
│   │   ├── session.py                 # async engine/sessionmaker + get_db (Task 2)
│   │   └── models.py                  # ORM models (Task 3)
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py                    # auth request/response (Task 6)
│   │   ├── product.py                 # product + candidate schemas (Task 4)
│   │   ├── recommendation.py          # recommend request/response (Task 4)
│   │   └── me.py                      # saved/history schemas (Task 13)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py                # bcrypt + JWT helpers (Task 5)
│   │   ├── deps.py                    # auth dependencies (Task 6)
│   │   ├── errors.py                  # error envelope + handlers (Task 7)
│   │   ├── logging.py                 # request-id logging middleware (Task 7)
│   │   └── rate_limit.py              # slowapi limiter (Task 8)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── sources/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # Candidate, CandidateFilters, provider ABC (Task 9)
│   │   │   ├── filtering.py           # pure score/relax functions (Task 9)
│   │   │   ├── catalog.py             # CatalogSource (Task 10)
│   │   │   ├── firecrawl_client.py    # FireCrawl wrapper (Task 11)
│   │   │   └── web.py                 # WebSource (Task 11)
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   ├── prompts.py             # system/user prompt builders (Task 12)
│   │   │   ├── schema.py              # curation JSON schema + validation (Task 12)
│   │   │   └── curator.py             # OpenAI GiftCurator (Task 12)
│   │   └── recommendation.py          # RecommendationService (Task 14)
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py                    # /auth router (Task 6)
│   │   ├── recommendations.py         # /recommendations router (Task 15)
│   │   ├── products.py                # public /products router (Task 13)
│   │   ├── me.py                      # /me router (Task 13)
│   │   └── admin.py                   # admin /products router (Task 13)
│   └── seed/
│       ├── __init__.py
│       ├── data.py                    # ~60 seed products (Task 16)
│       └── loader.py                  # seed runner (Task 16)
└── tests/
    ├── __init__.py
    ├── conftest.py                    # async SQLite engine, client, fakes (Task 2/6)
    ├── test_security.py               # Task 5
    ├── test_auth.py                   # Task 6
    ├── test_errors.py                 # Task 7
    ├── test_filtering.py             # Task 9
    ├── test_catalog_source.py         # Task 10
    ├── test_web_source.py             # Task 11
    ├── test_curator.py                # Task 12
    ├── test_recommendation.py         # Task 14
    ├── test_recommendations_api.py    # Task 15
    ├── test_products_api.py           # Task 13
    ├── test_me_api.py                 # Task 13
    └── test_admin_api.py              # Task 13
```

---

## Task 1: Project scaffold + config + health check

**Files:**
- Create: `backend/pyproject.toml`, `backend/.env.example`, `backend/app/__init__.py`, `backend/app/config.py`, `backend/app/main.py`
- Test: `backend/tests/__init__.py`, `backend/tests/test_health.py`

- [ ] **Step 1: Create `backend/pyproject.toml`**

```toml
[project]
name = "giftwell-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.30",
    "pydantic>=2.7",
    "pydantic-settings>=2.3",
    "sqlalchemy[asyncio]>=2.0.30",
    "asyncpg>=0.29",
    "alembic>=1.13",
    "PyJWT>=2.8",
    "bcrypt>=4.1",
    "openai>=1.40",
    "firecrawl-py>=1.2",
    "slowapi>=0.1.9",
    "python-multipart>=0.0.9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.2",
    "pytest-asyncio>=0.23",
    "httpx>=0.27",
    "aiosqlite>=0.20",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.setuptools.packages.find]
include = ["app*"]
```

- [ ] **Step 2: Create `backend/.env.example`**

```bash
# Database (Supabase Postgres connection string, async driver)
DATABASE_URL=postgresql+asyncpg://postgres:password@db.xxx.supabase.co:5432/postgres

# Auth
JWT_SECRET=change-me-to-a-long-random-string
JWT_EXPIRY_MINUTES=10080

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# FireCrawl (web candidate source)
FIRECRAWL_API_KEY=fc-...
WEB_SOURCE_MAX_RESULTS=8
WEB_SOURCE_TIMEOUT_SECONDS=20

# Rate limits (requests per window)
RATE_LIMIT_ANON=10/minute
RATE_LIMIT_AUTH=60/minute
RATE_LIMIT_DEFAULT=120/minute
```

- [ ] **Step 3: Create `backend/app/__init__.py`** (empty file)

- [ ] **Step 4: Create `backend/app/config.py`**

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///:memory:"
    jwt_secret: str = "test-secret"
    jwt_expiry_minutes: int = 10080
    jwt_algorithm: str = "HS256"

    openai_api_key: str = "test-openai-key"
    openai_model: str = "gpt-4o-mini"

    firecrawl_api_key: str = "test-firecrawl-key"
    web_source_max_results: int = 8
    web_source_timeout_seconds: int = 20

    rate_limit_anon: str = "10/minute"
    rate_limit_auth: str = "60/minute"
    rate_limit_default: str = "120/minute"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 5: Create `backend/app/main.py`** (minimal; expanded in Task 17)

```python
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="GiftWell API", version="0.1.0")

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 6: Create `backend/tests/__init__.py`** (empty) and write `backend/tests/test_health.py`**

```python
from httpx import ASGITransport, AsyncClient

from app.main import app


async def test_health_returns_ok():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
```

- [ ] **Step 7: Install and run the test**

Run: `cd backend && python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]" && pytest tests/test_health.py -v`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat(backend): scaffold FastAPI app with config and health check"
```

---

## Task 2: Async DB session + test harness

**Files:**
- Create: `backend/app/db/__init__.py`, `backend/app/db/base.py`, `backend/app/db/session.py`, `backend/tests/conftest.py`

- [ ] **Step 1: Create `backend/app/db/__init__.py`** (empty)

- [ ] **Step 2: Create `backend/app/db/base.py`**

```python
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

- [ ] **Step 3: Create `backend/app/db/session.py`**

```python
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, future=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
```

- [ ] **Step 4: Create `backend/tests/conftest.py`** (shared async SQLite harness; extended in later tasks)

```python
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.db.base import Base
from app.db.session import get_db
from app.db import models as _models  # noqa: F401  (populate metadata; added Task 3)
from app.main import app


@pytest.fixture
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine) -> AsyncSession:
    maker = async_sessionmaker(db_engine, expire_on_commit=False, class_=AsyncSession)
    async with maker() as session:
        yield session


@pytest.fixture
async def client(db_engine) -> AsyncClient:
    maker = async_sessionmaker(db_engine, expire_on_commit=False, class_=AsyncSession)

    async def override_get_db():
        async with maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
```

> Note: `tests/conftest.py` imports `app.db.models`; that module is created in Task 3. Run Task 3 before executing DB-backed tests.

- [ ] **Step 5: Commit**

```bash
git add backend/app/db backend/tests/conftest.py
git commit -m "feat(backend): async SQLAlchemy session and SQLite test harness"
```

---

## Task 3: ORM models

**Files:**
- Create: `backend/app/db/models.py`
- Test: `backend/tests/test_models.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_models.py`**

```python
from sqlalchemy import select

from app.db.models import Product, User


async def test_product_persists_with_json_tags(db_session):
    product = Product(
        name="Cozy Wool Socks",
        description="Warm merino socks",
        price_cents=2500,
        category="apparel",
        occasion_tags=["birthday", "christmas"],
        recipient_tags=["dad", "friend"],
        vibe_tags=["cozy"],
        product_url="https://example.com/socks",
    )
    db_session.add(product)
    await db_session.commit()

    row = (await db_session.execute(select(Product))).scalar_one()
    assert row.id is not None
    assert row.occasion_tags == ["birthday", "christmas"]
    assert row.source == "catalog"
    assert row.in_stock is True


async def test_user_defaults(db_session):
    user = User(email="a@b.com", password_hash="x", name="A")
    db_session.add(user)
    await db_session.commit()
    row = (await db_session.execute(select(User))).scalar_one()
    assert row.is_admin is False
    assert row.id is not None
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd backend && pytest tests/test_models.py -v`
Expected: FAIL (`ModuleNotFoundError`/`ImportError` for `app.db.models`)

- [ ] **Step 3: Create `backend/app/db/models.py`**

```python
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _uuid() -> str:
    return str(uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("product_url", name="uq_products_product_url"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    price_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    category: Mapped[str] = mapped_column(String(80), default="")
    occasion_tags: Mapped[list] = mapped_column(JSON, default=list)
    recipient_tags: Mapped[list] = mapped_column(JSON, default=list)
    vibe_tags: Mapped[list] = mapped_column(JSON, default=list)
    image_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    product_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    retailer: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="catalog")
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(120), default="")
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Search(Base):
    __tablename__ = "searches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True, index=True
    )
    input: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="search", cascade="all, delete-orphan"
    )


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    search_id: Mapped[str] = mapped_column(String(36), ForeignKey("searches.id"))
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"))
    rank: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    search: Mapped["Search"] = relationship(back_populates="recommendations")
    product: Mapped["Product"] = relationship()


class SavedProduct(Base):
    __tablename__ = "saved_products"
    __table_args__ = (
        UniqueConstraint("user_id", "product_id", name="uq_saved_user_product"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    product: Mapped["Product"] = relationship()
```

- [ ] **Step 4: Run to verify it passes**

Run: `cd backend && pytest tests/test_models.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/db/models.py backend/tests/test_models.py
git commit -m "feat(backend): ORM models for products, users, searches, recommendations, saved"
```

---

## Task 4: Pydantic schemas (product, candidate, recommendation)

**Files:**
- Create: `backend/app/schemas/__init__.py`, `backend/app/schemas/product.py`, `backend/app/schemas/recommendation.py`

- [ ] **Step 1: Create `backend/app/schemas/__init__.py`** (empty)

- [ ] **Step 2: Create `backend/app/schemas/product.py`**

```python
from pydantic import BaseModel, ConfigDict, Field


class ProductBase(BaseModel):
    name: str
    description: str = ""
    price_cents: int | None = None
    currency: str = "USD"
    category: str = ""
    occasion_tags: list[str] = Field(default_factory=list)
    recipient_tags: list[str] = Field(default_factory=list)
    vibe_tags: list[str] = Field(default_factory=list)
    image_url: str | None = None
    product_url: str | None = None
    retailer: str | None = None
    in_stock: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price_cents: int | None = None
    currency: str | None = None
    category: str | None = None
    occasion_tags: list[str] | None = None
    recipient_tags: list[str] | None = None
    vibe_tags: list[str] | None = None
    image_url: str | None = None
    product_url: str | None = None
    retailer: str | None = None
    in_stock: bool | None = None


class ProductOut(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source: str
```

- [ ] **Step 3: Create `backend/app/schemas/recommendation.py`**

```python
from pydantic import BaseModel, Field, model_validator

from app.schemas.product import ProductOut


class RecommendationRequest(BaseModel):
    recipient_details: str = Field(min_length=1, max_length=2000)
    occasion: str = Field(min_length=1, max_length=120)
    relationship_type: str = Field(min_length=1, max_length=120)
    budget_min_cents: int = Field(ge=0)
    budget_max_cents: int = Field(ge=0)
    vibes: list[str] = Field(default_factory=list, max_length=20)
    count: int = Field(default=5, ge=1, le=12)
    sources: list[str] = Field(default_factory=lambda: ["catalog"])

    @model_validator(mode="after")
    def _check(self) -> "RecommendationRequest":
        if self.budget_max_cents < self.budget_min_cents:
            raise ValueError("budget_max_cents must be >= budget_min_cents")
        allowed = {"catalog", "web"}
        bad = [s for s in self.sources if s not in allowed]
        if bad:
            raise ValueError(f"invalid sources: {bad}; allowed: {sorted(allowed)}")
        if not self.sources:
            raise ValueError("sources must not be empty")
        return self


class RecommendationItem(BaseModel):
    rank: int
    reason: str
    product: ProductOut


class RecommendationResponse(BaseModel):
    search_id: str
    request: RecommendationRequest
    recommendations: list[RecommendationItem]
    degraded: bool = False
```

- [ ] **Step 4: Quick import sanity check**

Run: `cd backend && python -c "from app.schemas.recommendation import RecommendationRequest; RecommendationRequest(recipient_details='x', occasion='birthday', relationship_type='friend', budget_min_cents=1000, budget_max_cents=5000); print('ok')"`
Expected: prints `ok`

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas
git commit -m "feat(backend): pydantic schemas for products and recommendations"
```

---

## Task 5: Security core (bcrypt + JWT)

**Files:**
- Create: `backend/app/core/__init__.py`, `backend/app/core/security.py`
- Test: `backend/tests/test_security.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_security.py`**

```python
import pytest

from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("hunter2")
    assert h != "hunter2"
    assert verify_password("hunter2", h) is True
    assert verify_password("wrong", h) is False


def test_jwt_roundtrip():
    token = create_access_token(subject="user-123")
    payload = decode_token(token)
    assert payload["sub"] == "user-123"


def test_decode_rejects_garbage():
    with pytest.raises(ValueError):
        decode_token("not-a-token")
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd backend && pytest tests/test_security.py -v`
Expected: FAIL (`ImportError`)

- [ ] **Step 3: Create `backend/app/core/__init__.py`** (empty) and `backend/app/core/security.py`**

```python
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import get_settings

settings = get_settings()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def create_access_token(subject: str, is_admin: bool = False) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "is_admin": is_admin,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expiry_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except jwt.PyJWTError as exc:
        raise ValueError("invalid token") from exc
```

- [ ] **Step 4: Run to verify it passes**

Run: `cd backend && pytest tests/test_security.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/security.py backend/app/core/__init__.py backend/tests/test_security.py
git commit -m "feat(backend): bcrypt password hashing and JWT helpers"
```

---

## Task 6: Auth dependencies + /auth router

**Files:**
- Create: `backend/app/schemas/auth.py`, `backend/app/core/deps.py`, `backend/app/api/__init__.py`, `backend/app/api/auth.py`
- Modify: `backend/app/main.py` (register router), `backend/tests/conftest.py` (auth helpers)
- Test: `backend/tests/test_auth.py`

- [ ] **Step 1: Create `backend/app/schemas/auth.py`**

```python
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    is_admin: bool
```

> `EmailStr` requires `email-validator`. Add `"email-validator>=2.1"` to `dependencies` in `pyproject.toml` and re-run `pip install -e ".[dev]"`.

- [ ] **Step 2: Create `backend/app/core/deps.py`**

```python
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.models import User
from app.db.session import get_db


async def _user_from_token(token: str, db: AsyncSession) -> User | None:
    try:
        payload = decode_token(token)
    except ValueError:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    return (
        await db.execute(select(User).where(User.id == user_id))
    ).scalar_one_or_none()


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return authorization.split(" ", 1)[1].strip()


async def get_optional_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    token = _extract_bearer(authorization)
    if not token:
        return None
    return await _user_from_token(token, db)


async def get_current_user(
    user: User | None = Depends(get_optional_user),
) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="authentication required"
        )
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="admin access required"
        )
    return user
```

- [ ] **Step 3: Write the failing test `backend/tests/test_auth.py`**

```python
async def test_signup_then_me(client):
    resp = await client.post(
        "/auth/signup",
        json={"email": "a@b.com", "password": "password123", "name": "Ann"},
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]

    me = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "a@b.com"
    assert me.json()["is_admin"] is False


async def test_duplicate_email_rejected(client):
    body = {"email": "dup@b.com", "password": "password123", "name": "D"}
    assert (await client.post("/auth/signup", json=body)).status_code == 201
    second = await client.post("/auth/signup", json=body)
    assert second.status_code == 409


async def test_login_wrong_password(client):
    await client.post(
        "/auth/signup",
        json={"email": "c@b.com", "password": "password123", "name": "C"},
    )
    bad = await client.post(
        "/auth/login", json={"email": "c@b.com", "password": "nope"}
    )
    assert bad.status_code == 401


async def test_me_requires_auth(client):
    assert (await client.get("/auth/me")).status_code == 401
```

- [ ] **Step 4: Run to verify it fails**

Run: `cd backend && pytest tests/test_auth.py -v`
Expected: FAIL (404 — router not registered)

- [ ] **Step 5: Create `backend/app/api/__init__.py`** (empty) and `backend/app/api/auth.py`**

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=TokenResponse, status_code=201)
async def signup(body: SignupRequest, db: AsyncSession = Depends(get_db)):
    existing = (
        await db.execute(select(User).where(User.email == body.email))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="email already registered")
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        name=body.name,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    token = create_access_token(subject=user.id, is_admin=user.is_admin)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (
        await db.execute(select(User).where(User.email == body.email))
    ).scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid credentials")
    token = create_access_token(subject=user.id, is_admin=user.is_admin)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return user
```

- [ ] **Step 6: Register the router in `backend/app/main.py`**

Replace the body of `create_app` so it includes the auth router:

```python
from fastapi import FastAPI

from app.api import auth


def create_app() -> FastAPI:
    app = FastAPI(title="GiftWell API", version="0.1.0")

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    return app


app = create_app()
```

- [ ] **Step 7: Add an auth helper to `backend/tests/conftest.py`** (append at end)

```python
@pytest.fixture
async def auth_headers(client):
    async def _make(email="user@test.com", password="password123"):
        await client.post(
            "/auth/signup", json={"email": email, "password": password, "name": "U"}
        )
        login = await client.post(
            "/auth/login", json={"email": email, "password": password}
        )
        token = login.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _make
```

> This helper covers the common authed-user case. Admin promotion is handled by a dedicated `admin_headers` fixture in Task 13's admin tests (it flips `is_admin` directly in the DB).

- [ ] **Step 8: Run to verify it passes**

Run: `cd backend && pip install -e ".[dev]" && pytest tests/test_auth.py -v`
Expected: PASS

- [ ] **Step 9: Commit**

```bash
git add backend/app/schemas/auth.py backend/app/core/deps.py backend/app/api backend/app/main.py backend/tests/conftest.py backend/tests/test_auth.py backend/pyproject.toml
git commit -m "feat(backend): JWT auth dependencies and /auth signup/login/me"
```

---

## Task 7: Error envelope + request-id logging

**Files:**
- Create: `backend/app/core/errors.py`, `backend/app/core/logging.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_errors.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_errors.py`**

```python
async def test_404_has_error_envelope(client):
    resp = await client.get("/auth/me")  # 401 path
    body = resp.json()
    assert "error" in body
    assert set(body["error"].keys()) >= {"code", "message", "request_id"}


async def test_request_id_header_present(client):
    resp = await client.get("/health")
    assert "x-request-id" in {k.lower() for k in resp.headers.keys()}
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd backend && pytest tests/test_errors.py -v`
Expected: FAIL (no `error` envelope / no `x-request-id`)

- [ ] **Step 3: Create `backend/app/core/logging.py`**

```python
import logging
import sys
import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(logging.INFO)


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        token = request_id_ctx.set(rid)
        logging.getLogger("giftwell.request").info(
            "%s %s", request.method, request.url.path
        )
        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(token)
        response.headers["x-request-id"] = rid
        return response
```

- [ ] **Step 4: Create `backend/app/core/errors.py`**

```python
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import request_id_ctx

logger = logging.getLogger("giftwell.error")


def _envelope(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id_ctx.get(),
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def _http(_: Request, exc: HTTPException):
        return _envelope(exc.status_code, f"http_{exc.status_code}", str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        return _envelope(422, "validation_error", str(exc.errors()))

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        logger.exception("unhandled error: %s", exc)
        return _envelope(500, "internal_error", "internal server error")
```

- [ ] **Step 5: Wire into `backend/app/main.py`**

```python
from fastapi import FastAPI

from app.api import auth
from app.core.errors import register_exception_handlers
from app.core.logging import RequestIdMiddleware, configure_logging


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="GiftWell API", version="0.1.0")
    app.add_middleware(RequestIdMiddleware)
    register_exception_handlers(app)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    return app


app = create_app()
```

- [ ] **Step 6: Run to verify it passes**

Run: `cd backend && pytest tests/test_errors.py tests/test_auth.py -v`
Expected: PASS (auth tests still green with the envelope)

- [ ] **Step 7: Commit**

```bash
git add backend/app/core/errors.py backend/app/core/logging.py backend/app/main.py backend/tests/test_errors.py
git commit -m "feat(backend): consistent error envelope and request-id logging"
```

---

## Task 8: Rate limiting (slowapi)

**Files:**
- Create: `backend/app/core/rate_limit.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Create `backend/app/core/rate_limit.py`**

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings

settings = get_settings()


def _key(request) -> str:
    auth = request.headers.get("authorization")
    if auth:
        return f"auth:{auth[:40]}"
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(key_func=_key, default_limits=[settings.rate_limit_default])


def recommend_rate_limit(key: str) -> str:
    """Dynamic limit: looser for authenticated callers.

    slowapi 0.1.9 passes the key-function result (our `_key`) when the limit
    provider declares a `key` parameter, so we branch on the key prefix.
    """
    if key.startswith("auth:"):
        return settings.rate_limit_auth
    return settings.rate_limit_anon
```

- [ ] **Step 2: Wire into `backend/app/main.py`** (add limiter to app state + handler)

Add these imports and lines inside `create_app` (after `app = FastAPI(...)`):

```python
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.rate_limit import limiter

# inside create_app, after creating app:
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

> The per-route decorator (`@limiter.limit(recommend_rate_limit)`) is applied to `/recommendations` in Task 15. This task only installs the limiter globally.

- [ ] **Step 3: Run the existing suite to confirm nothing breaks**

Run: `cd backend && pytest -q`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add backend/app/core/rate_limit.py backend/app/main.py
git commit -m "feat(backend): install slowapi rate limiter"
```

---

## Task 9: Candidate provider interface + pure filtering logic

**Files:**
- Create: `backend/app/services/__init__.py`, `backend/app/services/sources/__init__.py`, `backend/app/services/sources/base.py`, `backend/app/services/sources/filtering.py`
- Test: `backend/tests/test_filtering.py`

- [ ] **Step 1: Create `backend/app/services/__init__.py`** and `backend/app/services/sources/__init__.py`** (both empty)

- [ ] **Step 2: Create `backend/app/services/sources/base.py`**

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class CandidateFilters:
    recipient_details: str
    occasion: str
    relationship_type: str
    budget_min_cents: int
    budget_max_cents: int
    vibes: list[str] = field(default_factory=list)
    limit: int = 30


@dataclass
class Candidate:
    candidate_id: str          # stable id used by the LLM to reference this item
    name: str
    description: str
    price_cents: int | None
    currency: str
    category: str
    occasion_tags: list[str]
    recipient_tags: list[str]
    vibe_tags: list[str]
    image_url: str | None
    product_url: str | None
    retailer: str | None
    source: str                # "catalog" | "web"
    product_id: str | None = None  # set when backed by a products row


class CandidateProvider(ABC):
    name: str

    @abstractmethod
    async def get_candidates(
        self, filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        ...
```

- [ ] **Step 3: Write the failing test `backend/tests/test_filtering.py`**

```python
from app.services.sources.base import Candidate, CandidateFilters
from app.services.sources.filtering import in_budget, score_candidate, select_candidates


def _c(**kw) -> Candidate:
    base = dict(
        candidate_id="x", name="n", description="", price_cents=2000, currency="USD",
        category="", occasion_tags=[], recipient_tags=[], vibe_tags=[],
        image_url=None, product_url=None, retailer=None, source="catalog",
    )
    base.update(kw)
    return Candidate(**base)


def _filters(**kw) -> CandidateFilters:
    base = dict(
        recipient_details="loves hiking", occasion="birthday",
        relationship_type="friend", budget_min_cents=1000, budget_max_cents=5000,
        vibes=["outdoorsy"], limit=10,
    )
    base.update(kw)
    return CandidateFilters(**base)


def test_in_budget():
    f = _filters()
    assert in_budget(_c(price_cents=3000), f) is True
    assert in_budget(_c(price_cents=9000), f) is False
    assert in_budget(_c(price_cents=None), f) is True  # unknown price not excluded


def test_score_rewards_tag_overlap():
    f = _filters()
    strong = _c(occasion_tags=["birthday"], vibe_tags=["outdoorsy"])
    weak = _c(occasion_tags=["wedding"], vibe_tags=["formal"])
    assert score_candidate(strong, f) > score_candidate(weak, f)


def test_select_filters_budget_and_sorts_by_score():
    f = _filters(limit=2)
    items = [
        _c(candidate_id="a", price_cents=2000, occasion_tags=["birthday"]),
        _c(candidate_id="b", price_cents=9000, occasion_tags=["birthday"]),  # over budget
        _c(candidate_id="c", price_cents=2500, vibe_tags=["outdoorsy"]),
        _c(candidate_id="d", price_cents=2500),  # no overlap
    ]
    chosen = select_candidates(items, f)
    ids = [c.candidate_id for c in chosen]
    assert "b" not in ids          # over budget removed
    assert ids[:2] == ["a", "c"]   # highest scores first, limit respected


def test_select_relaxes_when_too_few():
    f = _filters(budget_min_cents=1000, budget_max_cents=2000, limit=5)
    items = [_c(candidate_id=str(i), price_cents=2400) for i in range(4)]  # all slightly over
    chosen = select_candidates(items, f, min_results=3)
    assert len(chosen) >= 3  # budget widened to include the ~2400 items
```

- [ ] **Step 4: Run to verify it fails**

Run: `cd backend && pytest tests/test_filtering.py -v`
Expected: FAIL (`ImportError`)

- [ ] **Step 5: Create `backend/app/services/sources/filtering.py`**

```python
from app.services.sources.base import Candidate, CandidateFilters


def in_budget(c: Candidate, f: CandidateFilters, slack: float = 0.0) -> bool:
    if c.price_cents is None:
        return True
    lo = int(f.budget_min_cents * (1 - slack))
    hi = int(f.budget_max_cents * (1 + slack))
    return lo <= c.price_cents <= hi


def score_candidate(c: Candidate, f: CandidateFilters) -> int:
    score = 0
    if f.occasion.lower() in [t.lower() for t in c.occasion_tags]:
        score += 3
    rel = f.relationship_type.lower()
    if rel in [t.lower() for t in c.recipient_tags]:
        score += 2
    vibes = {v.lower() for v in f.vibes}
    score += 2 * len(vibes & {t.lower() for t in c.vibe_tags})
    details = f.recipient_details.lower()
    for tag in c.recipient_tags + c.vibe_tags + c.occasion_tags:
        if tag.lower() in details:
            score += 1
    return score


def select_candidates(
    items: list[Candidate],
    f: CandidateFilters,
    min_results: int = 5,
) -> list[Candidate]:
    """Filter by budget then sort by score. Relax budget if too few survive."""
    for slack in (0.0, 0.25, 0.5):
        kept = [c for c in items if in_budget(c, f, slack)]
        if len(kept) >= min(min_results, len(items)) or slack == 0.5:
            kept.sort(key=lambda c: score_candidate(c, f), reverse=True)
            return kept[: f.limit]
    return []  # unreachable
```

- [ ] **Step 6: Run to verify it passes**

Run: `cd backend && pytest tests/test_filtering.py -v`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add backend/app/services backend/tests/test_filtering.py
git commit -m "feat(backend): candidate provider interface and pure filtering/scoring"
```

---

## Task 10: CatalogSource (SQL-backed provider)

**Files:**
- Create: `backend/app/services/sources/catalog.py`
- Test: `backend/tests/test_catalog_source.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_catalog_source.py`**

```python
from app.db.models import Product
from app.services.sources.base import CandidateFilters
from app.services.sources.catalog import CatalogSource


async def _seed(db):
    db.add_all([
        Product(name="Trail Mug", description="", price_cents=2000, category="drinkware",
                occasion_tags=["birthday"], recipient_tags=["friend"],
                vibe_tags=["outdoorsy"], product_url="u1", in_stock=True),
        Product(name="Fancy Pen", description="", price_cents=9000, category="office",
                occasion_tags=["birthday"], recipient_tags=["colleague"],
                vibe_tags=["formal"], product_url="u2", in_stock=True),
        Product(name="Out Of Stock", description="", price_cents=2000, category="x",
                occasion_tags=["birthday"], recipient_tags=["friend"],
                vibe_tags=["outdoorsy"], product_url="u3", in_stock=False),
    ])
    await db.commit()


def _filters(**kw):
    base = dict(recipient_details="loves the outdoors", occasion="birthday",
                relationship_type="friend", budget_min_cents=1000,
                budget_max_cents=5000, vibes=["outdoorsy"], limit=10)
    base.update(kw)
    return CandidateFilters(**base)


async def test_catalog_returns_in_stock_in_budget_scored(db_session):
    await _seed(db_session)
    out = await CatalogSource().get_candidates(_filters(), db_session)
    ids = [c.name for c in out]
    assert "Trail Mug" in ids
    assert "Out Of Stock" not in ids       # in_stock filter
    assert "Fancy Pen" not in ids          # over budget
    assert out[0].source == "catalog"
    assert out[0].product_id is not None
    assert out[0].candidate_id == out[0].product_id
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd backend && pytest tests/test_catalog_source.py -v`
Expected: FAIL (`ImportError`)

- [ ] **Step 3: Create `backend/app/services/sources/catalog.py`**

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product
from app.services.sources.base import Candidate, CandidateFilters, CandidateProvider
from app.services.sources.filtering import select_candidates


def _to_candidate(p: Product) -> Candidate:
    return Candidate(
        candidate_id=p.id,
        product_id=p.id,
        name=p.name,
        description=p.description or "",
        price_cents=p.price_cents,
        currency=p.currency,
        category=p.category,
        occasion_tags=list(p.occasion_tags or []),
        recipient_tags=list(p.recipient_tags or []),
        vibe_tags=list(p.vibe_tags or []),
        image_url=p.image_url,
        product_url=p.product_url,
        retailer=p.retailer,
        source="catalog",
    )


class CatalogSource(CandidateProvider):
    name = "catalog"

    async def get_candidates(
        self, filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        rows = (
            await db.execute(select(Product).where(Product.in_stock.is_(True)))
        ).scalars().all()
        candidates = [_to_candidate(p) for p in rows]
        return select_candidates(candidates, filters)
```

- [ ] **Step 4: Run to verify it passes**

Run: `cd backend && pytest tests/test_catalog_source.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/sources/catalog.py backend/tests/test_catalog_source.py
git commit -m "feat(backend): CatalogSource provider over Supabase catalog"
```

---

## Task 11: FireCrawl client + WebSource

**Files:**
- Create: `backend/app/services/sources/firecrawl_client.py`, `backend/app/services/sources/web.py`
- Test: `backend/tests/test_web_source.py`

- [ ] **Step 1: Create `backend/app/services/sources/firecrawl_client.py`**

```python
import asyncio
import logging

from app.config import get_settings

logger = logging.getLogger("giftwell.firecrawl")

# JSON schema describing one product extracted from a page.
PRODUCT_EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "products": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "price_usd": {"type": "number"},
                    "image_url": {"type": "string"},
                    "product_url": {"type": "string"},
                    "retailer": {"type": "string"},
                },
                "required": ["name", "product_url"],
            },
        }
    },
    "required": ["products"],
}


class FirecrawlClient:
    """Thin async wrapper over firecrawl-py search+extract.

    Returns a list of raw product dicts: {name, description, price_usd,
    image_url, product_url, retailer}.
    """

    def __init__(self, api_key: str | None = None):
        settings = get_settings()
        self._api_key = api_key or settings.firecrawl_api_key
        self._max = settings.web_source_max_results
        self._timeout = settings.web_source_timeout_seconds

    async def search_products(self, query: str) -> list[dict]:
        return await asyncio.wait_for(
            asyncio.to_thread(self._search_blocking, query), timeout=self._timeout
        )

    def _search_blocking(self, query: str) -> list[dict]:
        from firecrawl import FirecrawlApp

        app = FirecrawlApp(api_key=self._api_key)
        result = app.search(
            query,
            limit=self._max,
            scrape_options={
                "formats": ["extract"],
                "extract": {
                    "schema": PRODUCT_EXTRACT_SCHEMA,
                    "prompt": "Extract purchasable gift products on this page.",
                },
            },
        )
        products: list[dict] = []
        for item in getattr(result, "data", result) or []:
            extract = (item.get("extract") if isinstance(item, dict) else None) or {}
            products.extend(extract.get("products", []))
        return products[: self._max]
```

> The exact firecrawl-py call signature may differ slightly by version; `_search_blocking` is the only place to adjust. It is isolated so `WebSource` and tests never depend on the SDK shape.

- [ ] **Step 2: Write the failing test `backend/tests/test_web_source.py`**

```python
from app.services.sources.base import CandidateFilters
from app.services.sources.web import WebSource


class FakeFirecrawl:
    def __init__(self, products):
        self._products = products

    async def search_products(self, query: str):
        return self._products


def _filters(**kw):
    base = dict(recipient_details="loves coffee", occasion="birthday",
                relationship_type="friend", budget_min_cents=1000,
                budget_max_cents=5000, vibes=["cozy"], limit=10)
    base.update(kw)
    return CandidateFilters(**base)


async def test_web_normalizes_and_budget_filters(db_session):
    fake = FakeFirecrawl([
        {"name": "Pour-Over Set", "description": "nice", "price_usd": 30.0,
         "image_url": "i", "product_url": "https://shop/p1", "retailer": "Shop"},
        {"name": "Espresso Machine", "price_usd": 900.0,
         "product_url": "https://shop/p2"},  # over budget -> dropped
        {"name": "No URL"},  # missing product_url -> dropped
    ])
    out = await WebSource(client=fake).get_candidates(_filters(), db_session)
    names = [c.name for c in out]
    assert names == ["Pour-Over Set"]
    assert out[0].source == "web"
    assert out[0].price_cents == 3000
    assert out[0].product_id is None
    assert out[0].candidate_id == "web:https://shop/p1"


async def test_web_source_errors_propagate_as_empty_on_caller(db_session):
    class Boom:
        async def search_products(self, q):
            raise RuntimeError("firecrawl down")
    # WebSource itself does not swallow; the recommendation service does (Task 14).
    import pytest
    with pytest.raises(RuntimeError):
        await WebSource(client=Boom()).get_candidates(_filters(), db_session)
```

- [ ] **Step 3: Run to verify it fails**

Run: `cd backend && pytest tests/test_web_source.py -v`
Expected: FAIL (`ImportError`)

- [ ] **Step 4: Create `backend/app/services/sources/web.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.sources.base import Candidate, CandidateFilters, CandidateProvider
from app.services.sources.filtering import select_candidates
from app.services.sources.firecrawl_client import FirecrawlClient


def _build_query(f: CandidateFilters) -> str:
    budget = f"under ${f.budget_max_cents // 100}"
    vibes = " ".join(f.vibes)
    return (
        f"gift ideas for {f.relationship_type} {f.occasion} {budget} "
        f"{vibes} {f.recipient_details}"
    ).strip()


def _to_candidate(raw: dict) -> Candidate | None:
    url = raw.get("product_url")
    if not url:
        return None
    price = raw.get("price_usd")
    price_cents = int(round(price * 100)) if isinstance(price, (int, float)) else None
    return Candidate(
        candidate_id=f"web:{url}",
        product_id=None,
        name=raw.get("name", "").strip() or "Untitled gift",
        description=raw.get("description", "") or "",
        price_cents=price_cents,
        currency="USD",
        category="",
        occasion_tags=[],
        recipient_tags=[],
        vibe_tags=[],
        image_url=raw.get("image_url"),
        product_url=url,
        retailer=raw.get("retailer"),
        source="web",
    )


class WebSource(CandidateProvider):
    name = "web"

    def __init__(self, client=None):
        self._client = client or FirecrawlClient()

    async def get_candidates(
        self, filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        raw = await self._client.search_products(_build_query(filters))
        candidates = [c for c in (_to_candidate(r) for r in raw) if c is not None]
        return select_candidates(candidates, filters, min_results=1)
```

- [ ] **Step 5: Run to verify it passes**

Run: `cd backend && pytest tests/test_web_source.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/sources/firecrawl_client.py backend/app/services/sources/web.py backend/tests/test_web_source.py
git commit -m "feat(backend): FireCrawl WebSource candidate provider"
```

---

## Task 12: AI curator (prompts + schema + OpenAI)

**Files:**
- Create: `backend/app/services/ai/__init__.py`, `backend/app/services/ai/prompts.py`, `backend/app/services/ai/schema.py`, `backend/app/services/ai/curator.py`
- Test: `backend/tests/test_curator.py`

- [ ] **Step 1: Create `backend/app/services/ai/__init__.py`** (empty)

- [ ] **Step 2: Create `backend/app/services/ai/schema.py`**

```python
from dataclasses import dataclass

CURATION_JSON_SCHEMA = {
    "name": "gift_curation",
    "schema": {
        "type": "object",
        "properties": {
            "recommendations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "candidate_id": {"type": "string"},
                        "reason": {"type": "string"},
                    },
                    "required": ["candidate_id", "reason"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["recommendations"],
        "additionalProperties": False,
    },
    "strict": True,
}


@dataclass
class Curation:
    candidate_id: str
    reason: str
    rank: int


def validate_curations(raw: dict, valid_ids: set[str], limit: int) -> list[Curation]:
    """Keep only recommendations referencing real candidate ids, de-duped, ranked."""
    out: list[Curation] = []
    seen: set[str] = set()
    for item in raw.get("recommendations", []):
        cid = item.get("candidate_id")
        if cid in valid_ids and cid not in seen:
            seen.add(cid)
            out.append(Curation(candidate_id=cid, reason=item.get("reason", ""),
                                rank=len(out) + 1))
        if len(out) >= limit:
            break
    return out
```

- [ ] **Step 3: Create `backend/app/services/ai/prompts.py`**

```python
import json

from app.services.sources.base import Candidate, CandidateFilters

SYSTEM_PROMPT = (
    "You are GiftWell's gift curator. You help people choose thoughtful, "
    "personal gifts. RULES:\n"
    "- Recommend ONLY from the provided candidate list, by candidate_id.\n"
    "- Respect the stated budget; do not suggest items outside it.\n"
    "- For each pick, write a warm, specific 1-2 sentence reason that ties the "
    "gift to the recipient's interests, relationship, occasion, and vibe.\n"
    "- Never invent product facts that are not in the candidate data.\n"
    "- Return between 1 and the requested number of recommendations, best first."
)


def build_user_message(
    filters: CandidateFilters, candidates: list[Candidate], count: int
) -> str:
    profile = {
        "recipient_details": filters.recipient_details,
        "occasion": filters.occasion,
        "relationship_type": filters.relationship_type,
        "budget_min_usd": round(filters.budget_min_cents / 100, 2),
        "budget_max_usd": round(filters.budget_max_cents / 100, 2),
        "vibes": filters.vibes,
        "desired_count": count,
    }
    items = [
        {
            "candidate_id": c.candidate_id,
            "name": c.name,
            "description": c.description,
            "price_usd": None if c.price_cents is None else round(c.price_cents / 100, 2),
            "category": c.category,
            "tags": sorted(set(c.occasion_tags + c.recipient_tags + c.vibe_tags)),
            "source": c.source,
        }
        for c in candidates
    ]
    return (
        "Recipient profile:\n"
        + json.dumps(profile, indent=2)
        + "\n\nCandidate gifts:\n"
        + json.dumps(items, indent=2)
        + f"\n\nChoose up to {count} best gifts and explain each."
    )
```

- [ ] **Step 4: Write the failing test `backend/tests/test_curator.py`**

```python
from app.services.ai.curator import GiftCurator
from app.services.ai.schema import validate_curations
from app.services.sources.base import Candidate, CandidateFilters


def _c(cid):
    return Candidate(candidate_id=cid, name=cid, description="", price_cents=2000,
                     currency="USD", category="", occasion_tags=[], recipient_tags=[],
                     vibe_tags=[], image_url=None, product_url=None, retailer=None,
                     source="catalog")


def _filters():
    return CandidateFilters(recipient_details="x", occasion="birthday",
                            relationship_type="friend", budget_min_cents=0,
                            budget_max_cents=9999, vibes=[])


def test_validate_drops_hallucinated_and_dupes():
    raw = {"recommendations": [
        {"candidate_id": "a", "reason": "r1"},
        {"candidate_id": "ghost", "reason": "nope"},
        {"candidate_id": "a", "reason": "dup"},
        {"candidate_id": "b", "reason": "r2"},
    ]}
    out = validate_curations(raw, {"a", "b"}, limit=5)
    assert [c.candidate_id for c in out] == ["a", "b"]
    assert [c.rank for c in out] == [1, 2]


async def test_curator_uses_injected_completion():
    async def fake_complete(system, user, schema):
        return {"recommendations": [{"candidate_id": "a", "reason": "great match"}]}

    curator = GiftCurator(complete_fn=fake_complete)
    out = await curator.curate(_filters(), [_c("a"), _c("b")], count=3)
    assert out[0].candidate_id == "a"
    assert out[0].reason == "great match"
    assert out[0].rank == 1
```

- [ ] **Step 5: Run to verify it fails**

Run: `cd backend && pytest tests/test_curator.py -v`
Expected: FAIL (`ImportError`)

- [ ] **Step 6: Create `backend/app/services/ai/curator.py`**

```python
import json
import logging

from app.config import get_settings
from app.services.ai.prompts import SYSTEM_PROMPT, build_user_message
from app.services.ai.schema import (
    CURATION_JSON_SCHEMA,
    Curation,
    validate_curations,
)
from app.services.sources.base import Candidate, CandidateFilters

logger = logging.getLogger("giftwell.curator")


async def _openai_complete(system: str, user: str, schema: dict) -> dict:
    from openai import AsyncOpenAI

    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    resp = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_schema", "json_schema": schema},
    )
    return json.loads(resp.choices[0].message.content)


class GiftCurator:
    def __init__(self, complete_fn=_openai_complete):
        self._complete = complete_fn

    async def curate(
        self, filters: CandidateFilters, candidates: list[Candidate], count: int
    ) -> list[Curation]:
        user = build_user_message(filters, candidates, count)
        raw = await self._complete(SYSTEM_PROMPT, user, CURATION_JSON_SCHEMA)
        valid_ids = {c.candidate_id for c in candidates}
        return validate_curations(raw, valid_ids, limit=count)
```

- [ ] **Step 7: Run to verify it passes**

Run: `cd backend && pytest tests/test_curator.py -v`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add backend/app/services/ai backend/tests/test_curator.py
git commit -m "feat(backend): OpenAI gift curator with structured output and validation"
```

---

## Task 13: Public products, member /me, and admin routers

**Files:**
- Create: `backend/app/schemas/me.py`, `backend/app/api/products.py`, `backend/app/api/me.py`, `backend/app/api/admin.py`
- Modify: `backend/app/main.py`, `backend/tests/conftest.py` (admin fixture)
- Test: `backend/tests/test_products_api.py`, `backend/tests/test_me_api.py`, `backend/tests/test_admin_api.py`

- [ ] **Step 1: Create `backend/app/schemas/me.py`**

```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.product import ProductOut


class SaveProductRequest(BaseModel):
    product_id: str


class SavedProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    product: ProductOut


class SearchSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    input: dict
    created_at: datetime


class SearchDetail(SearchSummary):
    recommendations: list["RecommendationDetail"]


class RecommendationDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rank: int
    reason: str
    product: ProductOut


SearchDetail.model_rebuild()
```

- [ ] **Step 2: Write failing test `backend/tests/test_products_api.py`**

```python
from app.db.models import Product


async def _seed(db_session):
    db_session.add_all([
        Product(name="A Mug", price_cents=2000, category="drinkware",
                occasion_tags=["birthday"], product_url="p1"),
        Product(name="B Pen", price_cents=9000, category="office", product_url="p2"),
    ])
    await db_session.commit()


async def test_list_products_filters_by_category(client, db_session):
    await _seed(db_session)
    resp = await client.get("/products", params={"category": "drinkware"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1 and items[0]["name"] == "A Mug"


async def test_get_product_404(client):
    assert (await client.get("/products/missing")).status_code == 404
```

- [ ] **Step 3: Create `backend/app/api/products.py`**

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product
from app.db.session import get_db
from app.schemas.product import ProductOut

router = APIRouter(prefix="/products", tags=["products"])


@router.get("")
async def list_products(
    db: AsyncSession = Depends(get_db),
    category: str | None = None,
    occasion: str | None = None,
    min_price_cents: int | None = None,
    max_price_cents: int | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    stmt = select(Product)
    if category:
        stmt = stmt.where(Product.category == category)
    if min_price_cents is not None:
        stmt = stmt.where(Product.price_cents >= min_price_cents)
    if max_price_cents is not None:
        stmt = stmt.where(Product.price_cents <= max_price_cents)
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    rows = (await db.execute(stmt.limit(limit).offset(offset))).scalars().all()
    # occasion is a JSON tag list: filter in Python
    if occasion:
        rows = [p for p in rows if occasion in (p.occasion_tags or [])]
    return {"items": [ProductOut.model_validate(p) for p in rows],
            "limit": limit, "offset": offset}


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: str, db: AsyncSession = Depends(get_db)):
    p = (
        await db.execute(select(Product).where(Product.id == product_id))
    ).scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="product not found")
    return p
```

- [ ] **Step 4: Write failing test `backend/tests/test_me_api.py`**

```python
from app.db.models import Product


async def _seed_product(db_session) -> str:
    p = Product(name="Mug", price_cents=2000, product_url="p1")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    return p.id


async def test_save_and_list_and_delete(client, db_session, auth_headers):
    pid = await _seed_product(db_session)
    headers = await auth_headers(email="saver@test.com")

    save = await client.post("/me/saved", json={"product_id": pid}, headers=headers)
    assert save.status_code == 201

    listed = await client.get("/me/saved", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    dele = await client.delete(f"/me/saved/{pid}", headers=headers)
    assert dele.status_code == 204
    assert len(((await client.get("/me/saved", headers=headers)).json())) == 0


async def test_saved_requires_auth(client):
    assert (await client.get("/me/saved")).status_code == 401
```

- [ ] **Step 5: Create `backend/app/api/me.py`**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user
from app.db.models import Product, SavedProduct, Search, User
from app.db.session import get_db
from app.schemas.me import (
    SaveProductRequest,
    SavedProductOut,
    SearchDetail,
    SearchSummary,
)

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/saved", response_model=list[SavedProductOut])
async def list_saved(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    rows = (
        await db.execute(
            select(SavedProduct)
            .options(selectinload(SavedProduct.product))
            .where(SavedProduct.user_id == user.id)
            .order_by(SavedProduct.created_at.desc())
        )
    ).scalars().all()
    return rows


@router.post("/saved", response_model=SavedProductOut, status_code=201)
async def save_product(
    body: SaveProductRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    product = (
        await db.execute(select(Product).where(Product.id == body.product_id))
    ).scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="product not found")
    existing = (
        await db.execute(
            select(SavedProduct).where(
                SavedProduct.user_id == user.id,
                SavedProduct.product_id == body.product_id,
            )
        )
    ).scalar_one_or_none()
    if existing:
        existing.product = product
        return existing
    saved = SavedProduct(user_id=user.id, product_id=body.product_id)
    db.add(saved)
    await db.commit()
    saved = (
        await db.execute(
            select(SavedProduct)
            .options(selectinload(SavedProduct.product))
            .where(SavedProduct.id == saved.id)
        )
    ).scalar_one()
    return saved


@router.delete("/saved/{product_id}", status_code=204)
async def unsave_product(
    product_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(SavedProduct).where(
                SavedProduct.user_id == user.id,
                SavedProduct.product_id == product_id,
            )
        )
    ).scalar_one_or_none()
    if row:
        await db.delete(row)
        await db.commit()
    return None


@router.get("/searches", response_model=list[SearchSummary])
async def list_searches(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    rows = (
        await db.execute(
            select(Search)
            .where(Search.user_id == user.id)
            .order_by(Search.created_at.desc())
        )
    ).scalars().all()
    return rows


@router.get("/searches/{search_id}", response_model=SearchDetail)
async def get_search(
    search_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    search = (
        await db.execute(
            select(Search)
            .options(selectinload(Search.recommendations).selectinload(
                __import__("app.db.models", fromlist=["Recommendation"]).Recommendation.product
            ))
            .where(Search.id == search_id, Search.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not search:
        raise HTTPException(status_code=404, detail="search not found")
    search.recommendations.sort(key=lambda r: r.rank)
    return search
```

> The nested `selectinload` import line is awkward; prefer adding `from app.db.models import Recommendation` to the top imports and using `selectinload(Search.recommendations).selectinload(Recommendation.product)`. Use the clean import form.

- [ ] **Step 6: Replace the awkward import in `me.py`** with a top-level import

Change the imports line to include `Recommendation`:
```python
from app.db.models import Product, Recommendation, SavedProduct, Search, User
```
and the `get_search` loader to:
```python
            .options(
                selectinload(Search.recommendations).selectinload(
                    Recommendation.product
                )
            )
```

- [ ] **Step 7: Write failing test `backend/tests/test_admin_api.py`**

```python
import pytest
from sqlalchemy import update

from app.db.models import User


@pytest.fixture
async def admin_headers(client, db_session):
    await client.post("/auth/signup",
                      json={"email": "admin@test.com", "password": "password123",
                            "name": "Admin"})
    await db_session.execute(
        update(User).where(User.email == "admin@test.com").values(is_admin=True)
    )
    await db_session.commit()
    login = await client.post("/auth/login",
                              json={"email": "admin@test.com", "password": "password123"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_non_admin_forbidden(client, auth_headers):
    headers = await auth_headers(email="plain@test.com")
    resp = await client.post("/admin/products",
                             json={"name": "X", "product_url": "u"}, headers=headers)
    assert resp.status_code == 403


async def test_admin_crud_and_import(client, admin_headers):
    create = await client.post(
        "/admin/products",
        json={"name": "Mug", "price_cents": 2000, "category": "drinkware",
              "product_url": "u1", "occasion_tags": ["birthday"]},
        headers=admin_headers,
    )
    assert create.status_code == 201
    pid = create.json()["id"]

    patch = await client.patch(f"/admin/products/{pid}",
                               json={"price_cents": 2500}, headers=admin_headers)
    assert patch.status_code == 200 and patch.json()["price_cents"] == 2500

    imp = await client.post(
        "/admin/products/import",
        json={"products": [
            {"name": "Pen", "price_cents": 500, "product_url": "u2"},
            {"name": "Book", "price_cents": 1500, "product_url": "u3"},
        ]},
        headers=admin_headers,
    )
    assert imp.status_code == 201 and imp.json()["created"] == 2

    dele = await client.delete(f"/admin/products/{pid}", headers=admin_headers)
    assert dele.status_code == 204
```

- [ ] **Step 8: Create `backend/app/api/admin.py`**

```python
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_admin
from app.db.models import Product, User
from app.db.session import get_db
from app.schemas.product import ProductCreate, ProductOut, ProductUpdate

router = APIRouter(prefix="/admin/products", tags=["admin"])


class ProductImport(BaseModel):
    products: list[ProductCreate]


@router.post("", response_model=ProductOut, status_code=201)
async def create_product(
    body: ProductCreate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    product = Product(**body.model_dump())
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


@router.patch("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: str,
    body: ProductUpdate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    product = (
        await db.execute(select(Product).where(Product.id == product_id))
    ).scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="product not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(product, key, value)
    await db.commit()
    await db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: str,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    product = (
        await db.execute(select(Product).where(Product.id == product_id))
    ).scalar_one_or_none()
    if product:
        await db.delete(product)
        await db.commit()
    return None


@router.post("/import", status_code=201)
async def import_products(
    body: ProductImport,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    for item in body.products:
        db.add(Product(**item.model_dump()))
    await db.commit()
    return {"created": len(body.products)}
```

- [ ] **Step 9: Register the three routers in `backend/app/main.py`**

Add imports `from app.api import admin, me, products` and inside `create_app`:
```python
    app.include_router(products.router)
    app.include_router(me.router)
    app.include_router(admin.router)
```

- [ ] **Step 10: Run the three test files**

Run: `cd backend && pytest tests/test_products_api.py tests/test_me_api.py tests/test_admin_api.py -v`
Expected: PASS

- [ ] **Step 11: Commit**

```bash
git add backend/app/schemas/me.py backend/app/api/products.py backend/app/api/me.py backend/app/api/admin.py backend/app/main.py backend/tests/test_products_api.py backend/tests/test_me_api.py backend/tests/test_admin_api.py
git commit -m "feat(backend): public products, member /me, and admin catalog routers"
```

---

## Task 14: RecommendationService (orchestration)

**Files:**
- Create: `backend/app/services/recommendation.py`
- Test: `backend/tests/test_recommendation.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_recommendation.py`**

```python
from app.db.models import Product, Search
from app.schemas.recommendation import RecommendationRequest
from app.services.recommendation import RecommendationService
from app.services.sources.base import Candidate


def _req(**kw):
    base = dict(recipient_details="loves coffee", occasion="birthday",
                relationship_type="friend", budget_min_cents=1000,
                budget_max_cents=5000, vibes=["cozy"], count=2, sources=["catalog"])
    base.update(kw)
    return RecommendationRequest(**base)


class FakeProvider:
    def __init__(self, name, candidates, fail=False):
        self.name = name
        self._candidates = candidates
        self._fail = fail

    async def get_candidates(self, filters, db):
        if self._fail:
            raise RuntimeError("provider down")
        return self._candidates


class FakeCurator:
    def __init__(self, picks):
        self._picks = picks  # list of (candidate_id, reason)

    async def curate(self, filters, candidates, count):
        from app.services.ai.schema import Curation
        return [Curation(candidate_id=c, reason=r, rank=i + 1)
                for i, (c, r) in enumerate(self._picks)]


async def _catalog_product(db) -> Product:
    p = Product(name="Mug", price_cents=2000, product_url="p1", source="catalog")
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


async def test_recommend_persists_and_returns(db_session):
    product = await _catalog_product(db_session)
    cand = Candidate(candidate_id=product.id, product_id=product.id, name="Mug",
                     description="", price_cents=2000, currency="USD", category="",
                     occasion_tags=[], recipient_tags=[], vibe_tags=[], image_url=None,
                     product_url="p1", retailer=None, source="catalog")
    service = RecommendationService(
        providers={"catalog": FakeProvider("catalog", [cand])},
        curator=FakeCurator([(product.id, "perfect for them")]),
    )
    resp = await service.recommend(_req(), db_session, user=None)
    assert resp.recommendations[0].product.id == product.id
    assert resp.recommendations[0].reason == "perfect for them"
    assert resp.degraded is False
    # persisted
    rows = (await db_session.execute(__import__("sqlalchemy").select(Search))).scalars().all()
    assert len(rows) == 1


async def test_web_candidate_is_upserted_to_products(db_session):
    web_cand = Candidate(candidate_id="web:https://shop/p9", product_id=None,
                         name="Web Gift", description="d", price_cents=3000,
                         currency="USD", category="", occasion_tags=[],
                         recipient_tags=[], vibe_tags=[], image_url="i",
                         product_url="https://shop/p9", retailer="Shop", source="web")
    service = RecommendationService(
        providers={"web": FakeProvider("web", [web_cand])},
        curator=FakeCurator([("web:https://shop/p9", "found online")]),
    )
    resp = await service.recommend(_req(sources=["web"]), db_session, user=None)
    item = resp.recommendations[0]
    assert item.product.source == "web"
    assert item.product.id  # got a real products row id
    from sqlalchemy import select
    from app.db.models import Product
    saved = (await db_session.execute(
        select(Product).where(Product.product_url == "https://shop/p9")
    )).scalar_one()
    assert saved.name == "Web Gift"


async def test_provider_failure_degrades_not_crashes(db_session):
    service = RecommendationService(
        providers={"catalog": FakeProvider("catalog", [], fail=True)},
        curator=FakeCurator([]),
    )
    resp = await service.recommend(_req(), db_session, user=None)
    assert resp.recommendations == []  # no candidates, but no crash


async def test_curator_failure_falls_back_to_candidates(db_session):
    product = await _catalog_product(db_session)
    cand = Candidate(candidate_id=product.id, product_id=product.id, name="Mug",
                     description="", price_cents=2000, currency="USD", category="",
                     occasion_tags=[], recipient_tags=[], vibe_tags=[], image_url=None,
                     product_url="p1", retailer=None, source="catalog")

    class BoomCurator:
        async def curate(self, *a, **k):
            raise RuntimeError("openai down")

    service = RecommendationService(
        providers={"catalog": FakeProvider("catalog", [cand])},
        curator=BoomCurator(),
    )
    resp = await service.recommend(_req(), db_session, user=None)
    assert resp.degraded is True
    assert resp.recommendations[0].product.id == product.id
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd backend && pytest tests/test_recommendation.py -v`
Expected: FAIL (`ImportError`)

- [ ] **Step 3: Create `backend/app/services/recommendation.py`**

```python
import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product, Recommendation, Search, User
from app.schemas.product import ProductOut
from app.schemas.recommendation import (
    RecommendationItem,
    RecommendationRequest,
    RecommendationResponse,
)
from app.services.sources.base import Candidate, CandidateFilters

logger = logging.getLogger("giftwell.recommend")


class RecommendationService:
    def __init__(self, providers: dict, curator):
        self._providers = providers  # {"catalog": CatalogSource(), "web": WebSource()}
        self._curator = curator

    async def recommend(
        self, req: RecommendationRequest, db: AsyncSession, user: User | None
    ) -> RecommendationResponse:
        filters = CandidateFilters(
            recipient_details=req.recipient_details,
            occasion=req.occasion,
            relationship_type=req.relationship_type,
            budget_min_cents=req.budget_min_cents,
            budget_max_cents=req.budget_max_cents,
            vibes=req.vibes,
            limit=30,
        )
        candidates = await self._gather(req.sources, filters, db)
        by_id = {c.candidate_id: c for c in candidates}

        degraded = False
        if candidates:
            try:
                curations = await self._curator.curate(filters, candidates, req.count)
            except Exception as exc:  # AI-failure fallback
                logger.warning("curator failed, falling back: %s", exc)
                degraded = True
                curations = self._fallback(candidates, req.count)
            if not curations:
                degraded = True
                curations = self._fallback(candidates, req.count)
        else:
            curations = []

        ordered = [(by_id[c.candidate_id], c.reason, c.rank)
                   for c in curations if c.candidate_id in by_id]

        search = Search(user_id=user.id if user else None, input=req.model_dump())
        db.add(search)
        await db.flush()

        items: list[RecommendationItem] = []
        for candidate, reason, rank in ordered:
            product = await self._ensure_product(candidate, db)
            db.add(Recommendation(search_id=search.id, product_id=product.id,
                                  rank=rank, reason=reason))
            items.append(RecommendationItem(
                rank=rank, reason=reason, product=ProductOut.model_validate(product)
            ))

        await db.commit()
        return RecommendationResponse(
            search_id=search.id, request=req, recommendations=items, degraded=degraded
        )

    async def _gather(
        self, sources: list[str], filters: CandidateFilters, db: AsyncSession
    ) -> list[Candidate]:
        providers = [self._providers[s] for s in sources if s in self._providers]

        async def run(provider):
            try:
                return await provider.get_candidates(filters, db)
            except Exception as exc:  # source-failure fallback
                logger.warning("source %s failed: %s", provider.name, exc)
                return []

        results = await asyncio.gather(*[run(p) for p in providers])
        merged: dict[str, Candidate] = {}
        for group in results:
            for c in group:
                merged.setdefault(c.candidate_id, c)
        return list(merged.values())

    def _fallback(self, candidates: list[Candidate], count: int):
        from app.services.ai.schema import Curation

        top = candidates[:count]
        return [Curation(candidate_id=c.candidate_id,
                         reason="A thoughtful pick within your budget.", rank=i + 1)
                for i, c in enumerate(top)]

    async def _ensure_product(self, candidate: Candidate, db: AsyncSession) -> Product:
        if candidate.product_id:
            return (
                await db.execute(
                    select(Product).where(Product.id == candidate.product_id)
                )
            ).scalar_one()
        # Web candidate: upsert by product_url
        existing = (
            await db.execute(
                select(Product).where(Product.product_url == candidate.product_url)
            )
        ).scalar_one_or_none()
        if existing:
            return existing
        product = Product(
            name=candidate.name,
            description=candidate.description,
            price_cents=candidate.price_cents,
            currency=candidate.currency,
            category=candidate.category,
            occasion_tags=candidate.occasion_tags,
            recipient_tags=candidate.recipient_tags,
            vibe_tags=candidate.vibe_tags,
            image_url=candidate.image_url,
            product_url=candidate.product_url,
            retailer=candidate.retailer,
            source="web",
        )
        db.add(product)
        await db.flush()
        return product
```

- [ ] **Step 4: Run to verify it passes**

Run: `cd backend && pytest tests/test_recommendation.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/recommendation.py backend/tests/test_recommendation.py
git commit -m "feat(backend): recommendation orchestration with merge, fallback, web upsert"
```

---

## Task 15: /recommendations router + rate limit

**Files:**
- Create: `backend/app/api/recommendations.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_recommendations_api.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_recommendations_api.py`**

```python
import pytest

from app.api.recommendations import get_recommendation_service
from app.db.models import Product
from app.main import app
from app.services.recommendation import RecommendationService
from app.services.sources.base import Candidate


class FakeProvider:
    name = "catalog"

    def __init__(self, candidates):
        self._candidates = candidates

    async def get_candidates(self, filters, db):
        return self._candidates


class FakeCurator:
    def __init__(self, picks):
        self._picks = picks

    async def curate(self, filters, candidates, count):
        from app.services.ai.schema import Curation
        return [Curation(candidate_id=c, reason=r, rank=i + 1)
                for i, (c, r) in enumerate(self._picks)]


@pytest.fixture
def override_service(db_session):
    async def _install(candidates, picks):
        service = RecommendationService(
            providers={"catalog": FakeProvider(candidates)},
            curator=FakeCurator(picks),
        )
        app.dependency_overrides[get_recommendation_service] = lambda: service
    yield _install
    app.dependency_overrides.pop(get_recommendation_service, None)


async def test_recommendations_anonymous(client, db_session, override_service):
    p = Product(name="Mug", price_cents=2000, product_url="p1", source="catalog")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    cand = Candidate(candidate_id=p.id, product_id=p.id, name="Mug", description="",
                     price_cents=2000, currency="USD", category="", occasion_tags=[],
                     recipient_tags=[], vibe_tags=[], image_url=None, product_url="p1",
                     retailer=None, source="catalog")
    await override_service([cand], [(p.id, "great")])

    resp = await client.post("/recommendations", json={
        "recipient_details": "loves coffee", "occasion": "birthday",
        "relationship_type": "friend", "budget_min_cents": 1000,
        "budget_max_cents": 5000, "vibes": ["cozy"], "count": 2,
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["recommendations"][0]["reason"] == "great"
    assert body["search_id"]


async def test_recommendations_validation_error(client):
    resp = await client.post("/recommendations", json={
        "recipient_details": "x", "occasion": "birthday",
        "relationship_type": "friend", "budget_min_cents": 5000,
        "budget_max_cents": 1000,  # max < min
    })
    assert resp.status_code == 422
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd backend && pytest tests/test_recommendations_api.py -v`
Expected: FAIL (404 — router missing)

- [ ] **Step 3: Create `backend/app/api/recommendations.py`**

```python
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_optional_user
from app.core.rate_limit import limiter, recommend_rate_limit
from app.db.models import User
from app.db.session import get_db
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse
from app.services.ai.curator import GiftCurator
from app.services.recommendation import RecommendationService
from app.services.sources.catalog import CatalogSource
from app.services.sources.web import WebSource

router = APIRouter(tags=["recommendations"])


def get_recommendation_service() -> RecommendationService:
    return RecommendationService(
        providers={"catalog": CatalogSource(), "web": WebSource()},
        curator=GiftCurator(),
    )


@router.post("/recommendations", response_model=RecommendationResponse)
@limiter.limit(recommend_rate_limit)
async def recommend(
    request: Request,
    body: RecommendationRequest,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
    service: RecommendationService = Depends(get_recommendation_service),
):
    return await service.recommend(body, db, user)
```

> slowapi requires the endpoint to accept a parameter named `request: Request`; keep it first.

- [ ] **Step 4: Register router in `backend/app/main.py`**

Add `from app.api import recommendations` and inside `create_app`:
```python
    app.include_router(recommendations.router)
```

- [ ] **Step 5: Run to verify it passes**

Run: `cd backend && pytest tests/test_recommendations_api.py -v`
Expected: PASS

- [ ] **Step 6: Run the full suite**

Run: `cd backend && pytest -q`
Expected: PASS (all tests green)

- [ ] **Step 7: Commit**

```bash
git add backend/app/api/recommendations.py backend/app/main.py backend/tests/test_recommendations_api.py
git commit -m "feat(backend): /recommendations endpoint with rate limiting"
```

---

## Task 16: Alembic migrations + seed data

**Files:**
- Create: `backend/alembic.ini`, `backend/migrations/env.py`, `backend/migrations/script.py.mako`, `backend/migrations/versions/0001_initial.py`, `backend/app/seed/__init__.py`, `backend/app/seed/data.py`, `backend/app/seed/loader.py`

- [ ] **Step 1: Initialize Alembic scaffolding**

Run: `cd backend && alembic init migrations`
This creates `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako`, `migrations/versions/`.

- [ ] **Step 2: Point `alembic.ini` at the env DB**

In `backend/alembic.ini`, set (URL is overridden in `env.py`, so a placeholder is fine):
```ini
sqlalchemy.url = driver://user:pass@localhost/dbname
```

- [ ] **Step 3: Replace `backend/migrations/env.py`** with an async, metadata-aware version

```python
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings
from app.db.base import Base
import app.db.models  # noqa: F401  (register tables)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
DB_URL = get_settings().database_url


def run_migrations_offline() -> None:
    context.configure(url=DB_URL, target_metadata=target_metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def _do_run(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(DB_URL)
    async with engine.connect() as connection:
        await connection.run_sync(_do_run)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

- [ ] **Step 4: Generate the initial migration against your Postgres dev DB**

Set `DATABASE_URL` in `.env` to your Supabase Postgres URL, then:
Run: `cd backend && alembic revision --autogenerate -m "initial schema"`
Expected: a new file in `migrations/versions/`. Rename it to `0001_initial.py` if desired.

- [ ] **Step 5: Apply the migration**

Run: `cd backend && alembic upgrade head`
Expected: tables created in Supabase. Verify in the Supabase dashboard.

- [ ] **Step 6: Create `backend/app/seed/__init__.py`** (empty) and `backend/app/seed/data.py`**

Provide ~60 products spanning categories/occasions/recipients/vibes/prices. Start with this representative slice and extend to ~60 following the same shape (vary `category`, `occasion_tags`, `recipient_tags`, `vibe_tags`, `price_cents`):

```python
SEED_PRODUCTS = [
    {"name": "Hand-Poured Soy Candle Set", "description": "Three calming scents.",
     "price_cents": 3200, "category": "home", "occasion_tags": ["birthday", "thank you"],
     "recipient_tags": ["friend", "mom", "partner"], "vibe_tags": ["cozy", "relaxing"],
     "image_url": "https://picsum.photos/seed/candle/400",
     "product_url": "https://example.com/candle", "retailer": "GiftWell Picks"},
    {"name": "Pour-Over Coffee Kit", "description": "Ceramic dripper + gooseneck kettle.",
     "price_cents": 6800, "category": "kitchen", "occasion_tags": ["birthday", "housewarming"],
     "recipient_tags": ["friend", "dad", "colleague"], "vibe_tags": ["cozy", "hobbyist"],
     "image_url": "https://picsum.photos/seed/coffee/400",
     "product_url": "https://example.com/coffee", "retailer": "GiftWell Picks"},
    {"name": "Leather Travel Journal", "description": "Refillable, hand-stitched.",
     "price_cents": 4500, "category": "stationery", "occasion_tags": ["graduation", "birthday"],
     "recipient_tags": ["friend", "sibling", "colleague"], "vibe_tags": ["thoughtful", "classic"],
     "image_url": "https://picsum.photos/seed/journal/400",
     "product_url": "https://example.com/journal", "retailer": "GiftWell Picks"},
    {"name": "Cozy Weighted Blanket", "description": "15 lb, breathable cotton.",
     "price_cents": 8900, "category": "home", "occasion_tags": ["christmas", "birthday"],
     "recipient_tags": ["partner", "mom", "friend"], "vibe_tags": ["cozy", "relaxing"],
     "image_url": "https://picsum.photos/seed/blanket/400",
     "product_url": "https://example.com/blanket", "retailer": "GiftWell Picks"},
    {"name": "Indoor Herb Garden Kit", "description": "Self-watering, grow basil & mint.",
     "price_cents": 5400, "category": "home", "occasion_tags": ["housewarming", "thank you"],
     "recipient_tags": ["mom", "friend", "partner"], "vibe_tags": ["hobbyist", "wholesome"],
     "image_url": "https://picsum.photos/seed/herbs/400",
     "product_url": "https://example.com/herbs", "retailer": "GiftWell Picks"},
    # ... continue to ~60 items, varying tags and price points ...
]
```

- [ ] **Step 7: Create `backend/app/seed/loader.py`**

```python
import asyncio

from sqlalchemy import select

from app.db.models import Product
from app.db.session import SessionLocal
from app.seed.data import SEED_PRODUCTS


async def seed() -> int:
    inserted = 0
    async with SessionLocal() as db:
        for item in SEED_PRODUCTS:
            exists = (
                await db.execute(
                    select(Product).where(Product.product_url == item["product_url"])
                )
            ).scalar_one_or_none()
            if exists:
                continue
            db.add(Product(**item))
            inserted += 1
        await db.commit()
    return inserted


if __name__ == "__main__":
    count = asyncio.run(seed())
    print(f"Seeded {count} products")
```

- [ ] **Step 8: Run the seeder against the dev DB**

Run: `cd backend && python -m app.seed.loader`
Expected: prints `Seeded N products`. Re-running prints `Seeded 0 products` (idempotent).

- [ ] **Step 9: Commit**

```bash
git add backend/alembic.ini backend/migrations backend/app/seed
git commit -m "feat(backend): Alembic migrations and catalog seed data"
```

---

## Task 17: Finalize app wiring + smoke run

**Files:**
- Modify: `backend/app/main.py` (confirm all routers + middleware), `backend/.env.example` (already done)

- [ ] **Step 1: Confirm `backend/app/main.py` final form**

```python
from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api import admin, auth, me, products, recommendations
from app.core.errors import register_exception_handlers
from app.core.logging import RequestIdMiddleware, configure_logging
from app.core.rate_limit import limiter


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="GiftWell API", version="0.1.0")

    app.state.limiter = limiter
    app.add_middleware(RequestIdMiddleware)
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    register_exception_handlers(app)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(recommendations.router)
    app.include_router(products.router)
    app.include_router(me.router)
    app.include_router(admin.router)
    return app


app = create_app()
```

- [ ] **Step 2: Run the full test suite**

Run: `cd backend && pytest -q`
Expected: ALL PASS

- [ ] **Step 3: Smoke-run the server** (requires real `.env` with keys + DB)

Run: `cd backend && uvicorn app.main:app --reload`
Then open `http://localhost:8000/docs` — confirm all endpoints render. `Ctrl-C` to stop.

- [ ] **Step 4: Commit**

```bash
git add backend/app/main.py
git commit -m "chore(backend): finalize app wiring"
```

---

## Task 18: README API integration guide

**Files:**
- Create: `backend/README.md`

- [ ] **Step 1: Write `backend/README.md`**

Include: overview; setup (`python -m venv`, `pip install -e ".[dev]"`, `.env` from `.env.example`); running migrations (`alembic upgrade head`) and seeding (`python -m app.seed.loader`); running the server (`uvicorn app.main:app --reload`); running tests (`pytest`). Then an endpoint reference for each route with method, path, auth requirement, request JSON example, and response JSON example:
- `POST /auth/signup`, `POST /auth/login`, `GET /auth/me`
- `POST /recommendations` (show `sources: ["catalog","web"]`, the full request body, and a response with `search_id`, `recommendations[].rank/reason/product`, and `degraded`)
- `GET /products`, `GET /products/{id}`
- `GET /me/searches`, `GET /me/searches/{id}`, `GET /me/saved`, `POST /me/saved`, `DELETE /me/saved/{product_id}`
- `POST /admin/products`, `PATCH /admin/products/{id}`, `DELETE /admin/products/{id}`, `POST /admin/products/import`

Document the auth flow (Bearer token in `Authorization` header), the error envelope shape (`{"error": {"code", "message", "request_id"}}`), rate-limit behavior (anon vs authed), and note that `/docs` provides live OpenAPI.

- [ ] **Step 2: Verify the documented curl examples work** against a running server (at least `/health`, `/auth/signup`, `/recommendations` with `sources: ["catalog"]`).

- [ ] **Step 3: Commit**

```bash
git add backend/README.md
git commit -m "docs(backend): API integration guide for frontend developers"
```

---

## Self-Review Notes

- **Spec coverage:** prompt architecture (Task 12), FastAPI REST API (Tasks 6–15), catalog DB connection (Tasks 2–3, 10), filtering for budget/occasion/recipient (Task 9), error handling (Task 7), rate limiting (Task 8), logging (Task 7), docs (Task 18), custom JWT auth (Tasks 5–6), anonymous + authed flows (Tasks 14–15), saved/history (Task 13), admin CRUD + import (Task 13), CatalogSource + WebSource/FireCrawl behind one interface (Tasks 9–11), concurrent multi-source gather + merge (Task 14), web-candidate upsert + `source` field (Tasks 3, 14), graceful degradation for source + AI failures (Task 14), seed data (Task 16). All spec sections map to a task.
- **Type consistency:** `Candidate`/`CandidateFilters` (Task 9) are used unchanged in Tasks 10–14; `Curation`/`validate_curations` (Task 12) are used in Tasks 12 and 14; `get_recommendation_service` (Task 15) is the override point used by its test. `RecommendationRequest.sources` validated in Task 4 is consumed in Tasks 14–15.
- **Out of scope (per spec):** frontend, admin UI, embeddings/vector search, OAuth/password-reset, payments.
```
