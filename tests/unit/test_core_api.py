from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from meeting_notes.config import Settings
from meeting_notes.core import NotFoundError
from meeting_notes.core.api import install_common, require_api_key


def _app(keys: list[str]) -> FastAPI:
    settings = Settings(_env_file=None, api={"api_keys": [SecretStr(k) for k in keys]})
    app = FastAPI()
    install_common(app, settings, version="test")

    @app.get("/secure", dependencies=[__import__("fastapi").Depends(require_api_key(settings))])
    async def secure() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/missing")
    async def missing() -> None:
        raise NotFoundError("nope")

    return app


def test_health_and_request_id() -> None:
    client = TestClient(_app([]))
    resp = client.get("/healthz", headers={"X-Request-ID": "abc"})
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "version": "test"}
    assert resp.headers["X-Request-ID"] == "abc"


def test_api_key_enforced_when_configured() -> None:
    client = TestClient(_app(["s3cret"]))
    assert client.get("/secure").status_code == 401
    assert client.get("/secure", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/secure", headers={"X-API-Key": "s3cret"}).status_code == 200


def test_open_when_no_keys() -> None:
    assert TestClient(_app([])).get("/secure").status_code == 200


def test_domain_errors_are_mapped() -> None:
    resp = TestClient(_app([])).get("/missing")
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == "not_found"
    assert body["request_id"]
