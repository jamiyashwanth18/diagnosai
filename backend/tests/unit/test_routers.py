"""Unit tests for the shared auth dependency every protected router is built with
(app/routers/__init__.py). No database needed: the dependency it wires is overridden
directly, the way a real router's tests would override `current_user`.
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth import current_user
from app.routers import protected_router


def _sample_app() -> FastAPI:
    router = protected_router(prefix="/widgets", tags=["Widgets"])

    @router.get("/")
    def list_widgets() -> dict[str, bool]:
        return {"ok": True}

    app = FastAPI()
    app.include_router(router)
    return app


def test_ac068_rejects_an_unauthenticated_request() -> None:
    client = TestClient(_sample_app())

    response = client.get("/widgets/")

    assert response.status_code == 401


def test_ac068_allows_an_authenticated_request() -> None:
    app = _sample_app()
    app.dependency_overrides[current_user] = lambda: object()
    client = TestClient(app)

    response = client.get("/widgets/")

    assert response.status_code == 200
    assert response.json() == {"ok": True}
