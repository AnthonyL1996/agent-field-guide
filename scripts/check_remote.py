#!/usr/bin/env python3
"""Compare the catalogue with the outside world: GitHub repositories and other links.

Exit codes: 0 everything was checked and is fine, 1 there are findings,
2 no findings, but some items could not be checked. "Unknown" is never a pass.
"""

import argparse
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, namedtuple

import check
from catalogue import DataError, github_repo, load_entries, load_yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.github.com"
AGENT = "agent-field-guide-link-check"
TIMEOUT = 20
ATTEMPTS = 3
MAX_REDIRECTS = 8

Response = namedtuple("Response", "status headers body")
Result = namedtuple("Result", "state item detail")  # state: ok, finding, unknown, manual


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def http_fetch(url, headers):
    """One GET without following redirects. Raises OSError when there is no HTTP answer."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, **headers})
    try:
        with _OPENER.open(request, timeout=TIMEOUT) as reply:
            return Response(reply.status, _lower(reply.headers), reply.read(2_000_000))
    except urllib.error.HTTPError as exc:
        with exc:
            return Response(exc.code, _lower(exc.headers), exc.read(100_000))
    except (OSError, ValueError) as exc:
        raise OSError(str(exc)) from exc
    except Exception as exc:  # http.client errors are not OSErrors
        raise OSError(f"{type(exc).__name__}: {exc}") from exc


def _lower(headers):
    return {k.lower(): v for k, v in headers.items()}


def rate_limited(response):
    if response.status == 429:
        return True
    return response.status == 403 and (
        response.headers.get("x-ratelimit-remaining") == "0"
        or "retry-after" in response.headers
        or b"rate limit" in response.body.lower())


def fetch_with_retry(fetch, url, headers, sleep):
    """Retry on network errors and 5xx. Return a Response, or a text with the reason."""
    reason = ""
    for attempt in range(ATTEMPTS):
        if attempt:
            sleep(2 ** attempt)
        try:
            response = fetch(url, headers)
        except OSError as exc:
            reason = f"no answer: {exc}"
            continue
        if response.status < 500:
            return response
        reason = f"HTTP {response.status}"
    return f"{reason} (after {ATTEMPTS} attempts)"


class GitHub:
    """GitHub API client that stops calling once the rate limit is hit."""

    def __init__(self, fetch, token, sleep):
        self.fetch, self.sleep = fetch, sleep
        self.headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            self.headers["Authorization"] = f"Bearer {token}"
        self.limited = False

    def get(self, path):
        """Return (kind, value), with kind ok, missing, moved or unknown."""
        if self.limited:
            return "unknown", "rate limit reached earlier in this run"
        response = fetch_with_retry(self.fetch, API + path, self.headers, self.sleep)
        if isinstance(response, str):
            return "unknown", response
        if rate_limited(response):
            self.limited = True
            return "unknown", "GitHub API rate limit"
        if response.status in (301, 302, 307, 308):
            return "moved", response.headers.get("location", "")
        if response.status in (404, 410, 451):
            return "missing", f"HTTP {response.status}"
        if response.status != 200:
            return "unknown", f"HTTP {response.status}"
        try:
            value = json.loads(response.body)
        except ValueError:
            return "unknown", "answer is not JSON"
        if not isinstance(value, dict):
            return "unknown", "answer has an unexpected shape"
        return "ok", value

    def new_name(self, location):
        """Resolve the target of a repository redirect to owner/repo, if possible."""
        if not location.startswith(API + "/"):
            return "an unknown location"
        kind, value = self.get(location[len(API):])
        return value.get("full_name", "an unknown name") if kind == "ok" else "an unknown name"


def plain_spdx(licence):
    """The licence as a simple SPDX-like id for comparison, or None if it is more complex."""
    if not re.fullmatch(r"[A-Za-z]+(-[A-Za-z0-9.]+)+|MIT|ISC", licence):
        return None
    return re.sub(r"-(only|or-later)$", "", licence).lower()


def check_repo(github, entry):
    """Return the results for one GitHub entry."""
    repo = github_repo(entry["url"])
    kind, info = github.get(f"/repos/{repo}")
    if kind == "unknown":
        return [Result("unknown", repo, info)]
    if kind == "missing":
        return [Result("finding", repo, f"repository not found ({info})")]
    if kind == "moved":
        return [Result("finding", repo, f"repository moved to {github.new_name(info)}")]
    if not isinstance(info.get("archived"), bool) or "license" not in info:
        return [Result("unknown", repo, "answer lacks the archived or license field")]

    results = []
    expected = entry.get("upstream") == "archived"
    if info["archived"] and not expected:
        results.append(Result("finding", repo, "repository is archived, the data does not say so"))
    if expected and not info["archived"]:
        results.append(Result("finding", repo, "repository is no longer archived, the data says it is"))

    detected = (info["license"] or {}).get("spdx_id")
    recorded = plain_spdx(entry["licence"])
    if recorded and detected and detected != "NOASSERTION" and plain_spdx(detected) != recorded:
        results.append(Result("finding", repo,
                              f"GitHub detects {detected}, the data says {entry['licence']}"))

    known = entry.get("licence_files") or {}
    if not known and info["license"]:
        results.append(Result("finding", repo, "a licence file now exists, the data says there is none"))
    for path, sha in known.items():
        kind, value = github.get(f"/repos/{repo}/contents/{urllib.parse.quote(path)}")
        if kind == "ok" and value.get("sha") == sha:
            continue
        if kind == "ok" and "sha" in value:
            results.append(Result("finding", repo, f"licence file {path} changed: read it again"))
        elif kind == "missing":
            results.append(Result("finding", repo, f"licence file {path} is gone"))
        else:
            results.append(Result("unknown", repo, f"{path}: {value if kind == 'unknown' else kind}"))
    return results or [Result("ok", repo, "")]


def same_page(old, new):
    """True if a redirect only adds or removes a trailing slash."""
    return old.rstrip("/") == new.rstrip("/")


def check_link(fetch, url, sleep):
    """Follow redirects by hand, so that permanent ones can be reported."""
    current, permanent = url, None
    for _ in range(MAX_REDIRECTS):
        response = fetch_with_retry(fetch, current, {}, sleep)
        if isinstance(response, str):
            return Result("unknown", url, response)
        if response.status in (301, 302, 303, 307, 308):
            target = urllib.parse.urljoin(current, response.headers.get("location", ""))
            if not target.startswith(("https://", "http://")):
                return Result("unknown", url, "redirect to an unsupported address")
            if response.status in (301, 308) and permanent is None and not same_page(current, target):
                permanent = target
            current = target
            continue
        if response.status in (404, 410):
            return Result("finding", url, f"HTTP {response.status}")
        if response.status != 200:
            return Result("unknown", url, f"HTTP {response.status}")
        if permanent:
            return Result("finding", url, f"moved permanently to {permanent}")
        return Result("ok", url, "")
    return Result("unknown", url, "too many redirects")


def collect_links(root, entries):
    """All external links, without the repositories that the API check covers."""
    urls = {e["url"] for e in entries}
    for path in check.files(root, "*.md", "llms.txt"):
        urls.update(t for t in check.link_targets(path) if t.startswith(("https://", "http://")))
    urls = {u.split("#")[0] for u in urls}
    covered = {e["url"] for e in entries if github_repo(e["url"])}
    return sorted(urls - covered)


def run(root, fetch=http_fetch, token=None, sleep=time.sleep):
    root = pathlib.Path(root)
    entries = load_entries(root)
    manual = {m["url"]: m["reason"] for m in load_yaml(root / "data" / "_manual-links.yaml") or []}
    github = GitHub(fetch, token, sleep)
    results = []
    for entry in entries:
        if github_repo(entry["url"]):
            results += check_repo(github, entry)
    for url in collect_links(root, entries):
        if url in manual:
            results.append(Result("manual", url, manual[url]))
        else:
            results.append(check_link(fetch, url, sleep))
    return results


def exit_code(results):
    states = {r.state for r in results}
    if "finding" in states:
        return 1
    return 2 if "unknown" in states or "ok" not in states else 0


def safe(text):
    """Outside text goes into the report as one line of inline code."""
    text = "".join(c if c.isprintable() else " " for c in str(text))[:300]
    return "`" + text.replace("`", "'").replace("|", "/") + "`"


def report(results):
    count = Counter(r.state for r in results)
    verdict = {0: "All checked items are fine.",
               1: "There are findings.",
               2: "Incomplete: some items could not be checked. This is not a pass."}[exit_code(results)]
    lines = ["# Remote check", "", f"**{verdict}**", "",
             f"{count['ok']} ok, {count['finding']} findings, {count['unknown']} unknown, "
             f"{count['manual']} to check by hand", ""]
    for state, title in (("finding", "Findings"), ("unknown", "Unknown (not checked)"),
                         ("manual", "Check by hand")):
        rows = [f"| {safe(r.item)} | {safe(r.detail)} |" for r in results if r.state == state]
        if rows:
            lines += [f"## {title}", "", "| Item | Detail |", "|---|---|", *rows, ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=pathlib.Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        results = run(args.root, token=os.environ.get("GITHUB_TOKEN"))
    except (DataError, OSError) as exc:
        print(f"Cannot run: {exc}", file=sys.stderr)
        return 1
    text = report(results)
    print(text)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
