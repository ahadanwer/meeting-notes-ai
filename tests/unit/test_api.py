from __future__ import annotations

from fastapi.testclient import TestClient

from meeting_notes.api import create_app
from meeting_notes.service import MeetingNotesService
from tests.conftest import NOTES


def client(settings, factory) -> TestClient:
    service = MeetingNotesService(settings, factory)
    return TestClient(create_app(settings, service))


def test_summaries_endpoint(settings, factory, fake_model, recap) -> None:
    fake_model.responses = [recap]
    with client(settings, factory) as c:
        resp = c.post("/v1/summaries", json={"notes": NOTES})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["recap"]["title"] == recap.title
    assert body["metrics"]["latency_ms"] >= 0


def test_validation_error_shape(settings, factory) -> None:
    with client(settings, factory) as c:
        resp = c.post("/v1/summaries", json={"notes": "short"})
    assert resp.status_code == 422
    assert resp.json()["code"] == "invalid_request"


def test_openapi_lists_routes(settings, factory) -> None:
    with client(settings, factory) as c:
        paths = c.get("/openapi.json").json()["paths"]
    assert {"/v1/summaries", "/v1/emails", "/v1/comparisons", "/healthz"} <= set(paths)
