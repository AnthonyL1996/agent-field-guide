import http.server
import json
import pathlib
import threading

import pytest

import check_remote as remote
from catalogue import load_yaml

FIXTURES = pathlib.Path(__file__).parent / "fixtures"
ANSWERS = json.loads((FIXTURES / "github.json").read_text())
REPO = "https://api.github.com/repos/example/tool"
FILE = REPO + "/contents/LICENSE"
SITE = "https://example.com/tool"


def answer(name):
    data = ANSWERS[name]
    return remote.Response(data["status"], data["headers"], json.dumps(data["body"]).encode())


def page(status, **headers):
    return remote.Response(status, headers, b"")


class Fetch:
    """Fake network. Unknown addresses raise, like a failed connection."""

    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, url, headers):
        self.calls.append((url, headers))
        if url not in self.answers:
            raise OSError("no route")
        return self.answers[url]


@pytest.fixture
def entry():
    return load_yaml(FIXTURES / "entries.yaml")[0]


def repo_results(entry, answers):
    fetch = Fetch(answers)
    github = remote.GitHub(fetch, None, lambda s: None)
    return remote.check_repo(github, entry), fetch


def one(entry, answers):
    results, _ = repo_results(entry, answers)
    assert len(results) == 1, results
    return results[0]


def test_unchanged_repository_is_ok(entry):
    assert one(entry, {REPO: answer("ok"), FILE: answer("file_same")}).state == "ok"


def test_changed_licence_file(entry):
    result = one(entry, {REPO: answer("ok"), FILE: answer("file_changed")})
    assert result.state == "finding" and "LICENSE changed" in result.detail


def test_changed_licence_type(entry):
    result = one(entry, {REPO: answer("relicensed"), FILE: answer("file_same")})
    assert result.state == "finding" and "BUSL-1.1" in result.detail


def test_deleted_licence_file(entry):
    result = one(entry, {REPO: answer("unlicensed"), FILE: answer("not_found")})
    assert result.state == "finding" and "gone" in result.detail


def test_new_licence_file(entry):
    entry["licence_files"] = {}
    assert one(entry, {REPO: answer("ok")}).state == "finding"
    assert one(entry, {REPO: answer("unlicensed")}).state == "ok"


def test_archived_repository(entry):
    result = one(entry, {REPO: answer("archived"), FILE: answer("file_same")})
    assert result.state == "finding" and "archived" in result.detail


def test_known_archived_repository(entry):
    entry["upstream"] = "archived"
    assert one(entry, {REPO: answer("archived"), FILE: answer("file_same")}).state == "ok"
    assert one(entry, {REPO: answer("ok"), FILE: answer("file_same")}).state == "finding"


def test_missing_repository(entry):
    result = one(entry, {REPO: answer("not_found")})
    assert result.state == "finding" and "not found" in result.detail


def test_moved_repository(entry):
    result = one(entry, {REPO: answer("moved"), "https://api.github.com/repositories/1": answer("renamed")})
    assert result.state == "finding" and "new-owner/tool" in result.detail


def test_rate_limit_is_unknown_and_stops_calls(entry):
    fetch = Fetch({REPO: answer("rate_limit")})
    github = remote.GitHub(fetch, None, lambda s: None)
    results = remote.check_repo(github, entry) + remote.check_repo(github, entry)
    assert [r.state for r in results] == ["unknown", "unknown"]
    assert "rate limit" in results[0].detail and results[0].item == "example/tool"
    assert len(fetch.calls) == 1


@pytest.mark.parametrize("name", ["server_error", "forbidden"])
def test_other_errors_are_unknown(entry, name):
    assert one(entry, {REPO: answer(name)}).state == "unknown"


def test_error_on_the_licence_file_is_unknown(entry):
    assert one(entry, {REPO: answer("ok"), FILE: answer("server_error")}).state == "unknown"


def test_unexpected_answer_is_unknown(entry):
    assert one(entry, {REPO: remote.Response(200, {}, b"{}")}).state == "unknown"
    assert one(entry, {REPO: remote.Response(200, {}, b"<html>")}).state == "unknown"


def link(answers):
    return remote.check_link(Fetch(answers), SITE, lambda s: None)


@pytest.mark.parametrize("status, state", [
    (200, "ok"), (404, "finding"), (410, "finding"),
    (401, "unknown"), (403, "unknown"), (429, "unknown"), (500, "unknown"), (503, "unknown"),
])
def test_link_status(status, state):
    assert link({SITE: page(status)}).state == state


def test_link_without_answer_is_unknown():
    assert link({}).state == "unknown"


def test_permanent_redirect_is_a_finding():
    result = link({SITE: page(301, location="/new"), "https://example.com/new": page(200)})
    assert result.state == "finding" and "https://example.com/new" in result.detail


@pytest.mark.parametrize("status, location", [(302, "/en"), (301, "/tool/")])
def test_harmless_redirects_are_ok(status, location):
    assert link({SITE: page(status, location=location), "https://example.com" + location: page(200)}).state == "ok"


def test_redirect_to_a_dead_page_is_a_finding():
    assert link({SITE: page(302, location="/gone"), "https://example.com/gone": page(404)}).state == "finding"


def test_redirect_loop_is_unknown():
    assert link({SITE: page(302, location=SITE)}).state == "unknown"


def test_transient_error_is_retried():
    answers = [page(503), page(200)]
    result = remote.check_link(lambda url, headers: answers.pop(0), SITE, lambda s: None)
    assert result.state == "ok"


@pytest.mark.parametrize("states, code", [
    (["ok"], 0), (["ok", "manual"], 0), (["ok", "unknown"], 2),
    (["ok", "unknown", "finding"], 1), (["manual"], 2), ([], 2),
])
def test_exit_code(states, code):
    results = [remote.Result(s, "x", "") for s in states]
    assert remote.exit_code(results) == code
    assert ("All checked items are fine" in remote.report(results)) == (code == 0)


def test_report_neutralises_outside_text():
    text = remote.report([remote.Result("finding", "x", "a`b|c\n# d")])
    assert "`a'b/c # d`" in text


@pytest.fixture
def small_repo(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "entries.yaml").write_text((FIXTURES / "entries.yaml").read_text())
    (tmp_path / "data" / "_manual-links.yaml").write_text(
        "- url: https://example.com/blocked\n  reason: blocks scripts\n")
    (tmp_path / "page.md").write_text("[a](https://example.com/blocked) [b](https://github.com/example/tool)")
    return tmp_path


def test_full_run(small_repo):
    fetch = Fetch({REPO: answer("ok"), FILE: answer("file_same"), SITE: page(200)})
    results = remote.run(small_repo, fetch, token="secret", sleep=lambda s: None)
    assert sorted(r.state for r in results) == ["manual", "ok", "ok"]
    # The token goes to the API only, and the repository page is not fetched twice.
    for url, headers in fetch.calls:
        assert ("Authorization" in headers) == url.startswith("https://api.github.com/")
    assert "https://github.com/example/tool" not in [url for url, _ in fetch.calls]


def test_main_writes_the_summary(small_repo, monkeypatch, capsys):
    monkeypatch.setattr(remote, "http_fetch", None)
    monkeypatch.setattr(remote, "run", lambda root, token: [remote.Result("unknown", "x", "HTTP 500")])
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(small_repo / "summary.md"))
    assert remote.main(["--root", str(small_repo)]) == 2
    assert "This is not a pass" in (small_repo / "summary.md").read_text()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        status = int(self.path.strip("/"))
        self.send_response(status)
        if status == 301:
            self.send_header("Location", "/200")
        self.end_headers()
        self.wfile.write(b"body")

    def log_message(self, *args):
        pass


def test_http_fetch_over_a_real_connection(monkeypatch):
    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        assert remote.http_fetch(base + "/200", {}).status == 200
        assert remote.http_fetch(base + "/404", {}).status == 404
        moved = remote.http_fetch(base + "/301", {})
        assert (moved.status, moved.headers["location"]) == (301, "/200")
    finally:
        server.shutdown()
        server.server_close()
    with pytest.raises(OSError):
        remote.http_fetch(base + "/200", {})
