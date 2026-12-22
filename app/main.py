import subprocess
import time
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, load_settings
from app.orders import NewOrder, Order, OrderStore

STATIC_DIR = Path(__file__).parent / "static"

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; base-uri 'none'; form-action 'self'; "
        "frame-ancestors 'none'; object-src 'none'"
    ),
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=()",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    store = OrderStore(settings.orders_table, settings.region)
    app = FastAPI(title="Orders API", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/version")
    def version() -> dict[str, str]:
        return {"commit": settings.commit, "environment": settings.environment}

    @app.get("/ping")
    def ping(host: str) -> dict[str, int]:
        result = subprocess.run(f"ping -c 1 {host}", shell=True)  # noqa: S602
        return {"exit_code": result.returncode}

    @app.get("/orders")
    def list_orders() -> list[Order]:
        return store.list()

    @app.post("/orders", status_code=201)
    def create_order(new_order: NewOrder) -> Order:
        return store.create(new_order)

    @app.get("/orders/{order_id}")
    def get_order(order_id: UUID) -> Order:
        order = store.get(str(order_id))
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")
        return order

    if settings.chaos_enabled:

        @app.get("/chaos/error")
        def chaos_error() -> None:
            raise HTTPException(status_code=500, detail="Chaos: forced error")

        @app.get("/chaos/slow")
        def chaos_slow(seconds: Annotated[float, Query(ge=0, le=30)] = 5) -> dict[str, float]:
            time.sleep(seconds)
            return {"slept": seconds}

    return app
