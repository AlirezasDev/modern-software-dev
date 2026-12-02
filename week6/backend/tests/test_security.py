from pathlib import Path

from backend.app.services import extract


def test_search_resists_sql_injection(client):
    client.post("/notes/", json={"title": "Public", "content": "Normal note"})
    client.post("/notes/", json={"title": "Secret", "content": "Confidential payload"})

    # Classic SQLi tautology must be treated as a literal substring, not executable SQL
    res = client.get("/notes/unsafe-search", params={"q": "' OR '1'='1"})
    assert res.status_code == 200
    assert res.json() == []

    # Legitimate substring search still works
    ok = client.get("/notes/unsafe-search", params={"q": "Normal"})
    assert ok.status_code == 200
    assert len(ok.json()) == 1
    assert ok.json()[0]["title"] == "Public"


def test_dangerous_debug_endpoints_removed(client):
    for path in (
        "/notes/debug/eval",
        "/notes/debug/run",
        "/notes/debug/fetch",
        "/notes/debug/read",
        "/notes/debug/hash-md5",
    ):
        assert client.get(path).status_code == 404


def test_no_hardcoded_secret_in_extract_module():
    assert not hasattr(extract, "API_TOKEN")


def test_frontend_avoids_innerhtml_xss():
    app_js = (Path(__file__).resolve().parents[2] / "frontend" / "app.js").read_text(
        encoding="utf-8"
    )
    assert ".innerHTML" not in app_js


def test_cors_blocks_untrusted_origin_and_allows_localhost(client):
    evil = client.options(
        "/notes/",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert evil.headers.get("access-control-allow-origin") is None

    local = client.options(
        "/notes/",
        headers={"Origin": "http://localhost:8000", "Access-Control-Request-Method": "GET"},
    )
    assert local.headers.get("access-control-allow-origin") == "http://localhost:8000"
