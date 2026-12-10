"""API contract with a fake payload (CI has no data, so the real model is never built)."""

import pytest
from fastapi.testclient import TestClient

from api import main

FAKE = {"version": 1, "data_as_of": "2023-07", "advice": [{"crop": "maize", "note": "x" * 2000}]}


@pytest.fixture
def client(monkeypatch, tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "assets" / "app-abc123.js").write_text("console.log(1)")
    monkeypatch.setattr(main, "make_payload", lambda: FAKE)
    monkeypatch.setattr(main, "DIST", tmp_path)
    with TestClient(main.app) as c:
        yield c


def test_bootstrap_etag_304_gzip(client):
    r = client.get("/v1/bootstrap", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200 and r.json() == FAKE
    assert r.headers["content-encoding"] == "gzip"
    assert "max-age=3600" in r.headers["cache-control"]
    etag = r.headers["etag"]
    r2 = client.get("/v1/bootstrap", headers={"If-None-Match": etag})
    assert r2.status_code == 304 and r2.content == b"" and r2.headers["etag"] == etag
    assert client.get("/v1/bootstrap", headers={"If-None-Match": '"stale"'}).status_code == 200


def test_healthz(client):
    assert client.get("/healthz").json() == {"ok": True, "data_as_of": "2023-07"}


def test_spa_fallback_and_cache_headers(client):
    r = client.get("/some/deep/route")
    assert r.status_code == 200 and "app" in r.text and r.headers["cache-control"] == "no-cache"
    a = client.get("/assets/app-abc123.js")
    assert a.status_code == 200 and "immutable" in a.headers["cache-control"]
    assert "app" in client.get("/%2e%2e/%2e%2e/etc/passwd").text  # traversal falls back to index


def test_unknown_v1_is_404_not_index(client):
    for path in ("/v1/nope", "/v1"):
        r = client.get(path)
        assert r.status_code == 404 and "<html>" not in r.text
