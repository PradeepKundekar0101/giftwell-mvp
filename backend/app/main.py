from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="GiftWell API", version="0.1.0")

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
