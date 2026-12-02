import importlib.util
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode

_SPEC = importlib.util.spec_from_file_location(
    "devpulse_v3_app", Path(__file__).resolve().parent / "app.py"
)
assert _SPEC and _SPEC.loader
_v3_module = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_v3_module)
create_wsgi_app = _v3_module.create_wsgi_app


def _call_wsgi(app, method="GET", path="/", query="", form=None):
    body_bytes = urlencode(form).encode("utf-8") if form else b""
    captured = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "CONTENT_LENGTH": str(len(body_bytes)),
        "wsgi.input": BytesIO(body_bytes),
    }
    body = b"".join(app(environ, start_response)).decode("utf-8")
    return captured["status"], captured["headers"], body


def test_v3_wsgi_ssr_crud_and_xss_escaping(tmp_path):
    app = create_wsgi_app(tmp_path / "v3.db")

    # Initial page
    status, _, html_body = _call_wsgi(app, "GET", "/")
    assert status == "200 OK"
    assert "0 total" in html_body

    # Create task with HTML characters to verify XSS escaping
    status, headers, _ = _call_wsgi(
        app,
        "POST",
        "/tasks",
        form={"title": "<script>alert(1)</script>", "notes": "SSR test", "priority": "high"},
    )
    assert status == "303 See Other"
    assert headers["Location"] == "/"

    # Verify rendered & escaped
    status, _, html_body = _call_wsgi(app, "GET", "/")
    assert status == "200 OK"
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_body
    assert "<script>alert(1)</script>" not in html_body
    assert "1 total" in html_body

    # Blank title redirects with error message
    status, headers, _ = _call_wsgi(app, "POST", "/tasks", form={"title": "   "})
    assert status == "303 See Other"
    assert "error=" in headers["Location"]

    # Toggle status -> done
    status, _, _ = _call_wsgi(app, "POST", "/tasks/1/toggle")
    assert status == "303 See Other"
    _, _, done_html = _call_wsgi(app, "GET", "/", query="status=done")
    assert "1 done" in done_html

    # Delete task & 404 on repeat
    assert _call_wsgi(app, "POST", "/tasks/1/delete")[0] == "303 See Other"
    assert _call_wsgi(app, "POST", "/tasks/1/delete")[0] == "404 Not Found"
