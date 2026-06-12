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
