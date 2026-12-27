#!/usr/bin/env python3
"""Offline checks. Each check has a name, and AGENTS.md refers to these names."""

import argparse
import datetime
import os
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

import yaml

import render
from catalogue import DataError, load_entries, load_pages, load_yaml, validate

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_LINES = 100
MAX_AGE_DAYS = 90  # Warn after this.
EXPIRED_DAYS = 180  # Fail after this.
SKIP_DIRS = {".git", ".venv", ".pytest_cache", "__pycache__", "node_modules"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
HTML_LINK = re.compile(r'\b(?:src|srcset|href)="([^"]+)"')


def files(root, *patterns):
    found = set()
    for pattern in patterns:
        found.update(p for p in root.rglob(pattern)
                     if p.is_file() and not SKIP_DIRS & set(p.relative_to(root).parts))
    return sorted(found)


def name(root, path):
    return path.relative_to(root).as_posix()


def prose(path):
    """Text without fenced code blocks and inline code."""
    text = re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def link_targets(path):
    text = prose(path)
    return LINK.findall(text) + HTML_LINK.findall(text)


def anchors(path):
    found = set()
    text = re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
    for heading in re.findall(r"^#+ +(.+?) *$", text, re.M):
        heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).lower()
        slug = re.sub(r"[^\w\- ]", "", heading).replace(" ", "-")
        number, unique = 0, slug
        while unique in found:
            number += 1
            unique = f"{slug}-{number}"
        found.add(unique)
    return found


def check_schema(root, today):
    return validate(load_entries(root), load_pages(root), today)


def check_generated(root, today):
    return render.differences(root)


def check_index(root, today):
    """README.md and llms.txt both link to every page and template."""
    errors = []
    pages = files(root, "guides/*.md", "catalogue/*.md", "templates/*", "data/README.md")
    pages = [p for p in pages if p.name != "LICENSE"]
    for index in ("README.md", "llms.txt"):
        linked = {(root / t.split("#")[0]).resolve() for t in link_targets(root / index)
                  if "://" not in t}
        errors += [f"{name(root, p)} is not linked from {index}"
                   for p in pages if p.resolve() not in linked]
    return errors


def check_links(root, today):
    """Internal links and heading anchors exist."""
    errors = []
    for path in files(root, "*.md", "llms.txt"):
        for target in link_targets(path):
            if re.match(r"(https?://|mailto:)", target):
                continue
            file_part, _, anchor = target.partition("#")
            destination = (path.parent / file_part).resolve() if file_part else path
            if root.resolve() not in [destination, *destination.parents] and file_part:
                errors.append(f"{name(root, path)}: link leaves the repository: {target}")
            elif not destination.exists():
                errors.append(f"{name(root, path)}: dead link {target}")
            elif anchor and destination.suffix == ".md" and anchor not in anchors(destination):
                errors.append(f"{name(root, path)}: no heading for {target}")
    return errors


def check_svg(root, today):
    errors = []
    for path in files(root, "*.svg"):
        try:
            tag = ET.parse(path).getroot().tag
        except ET.ParseError as exc:
            errors.append(f"{name(root, path)}: {exc}")
            continue
        if tag != "{http://www.w3.org/2000/svg}svg":
            errors.append(f"{name(root, path)}: root element is not svg")
    return errors


def check_yaml(root, today):
    errors = []
    for path in files(root, "*.yml", "*.yaml"):
        try:
            load_yaml(path)
        except DataError as exc:
            errors.append(str(exc))
    return errors


def check_templates(root, today):
    """Compose files stay on loopback, pin an image and say that we have not run them."""
    errors = []
    licence = root / "templates" / "LICENSE"
    if not licence.exists() or not licence.read_text(encoding="utf-8").startswith("MIT License"):
        errors.append("templates/LICENSE must be the MIT licence")
    composes = files(root, "templates/*.yml")
    if not composes:
        errors.append("no compose files found in templates/")
    for path in composes:
        label = name(root, path)
        if "Not run by us" not in path.read_text(encoding="utf-8"):
            errors.append(f"{label}: must say 'Not run by us'")
        data = load_yaml(path)
        services = data.get("services") if isinstance(data, dict) else None
        if not services:
            errors.append(f"{label}: no services")
            continue
        for service, spec in services.items():
            if not re.search(r":v\d[\w.-]*$", str(spec.get("image", ""))):
                errors.append(f"{label}: {service} needs an image with a version tag")
            if spec.get("network_mode") == "host":
                errors.append(f"{label}: {service} must not use the host network")
            for port in spec.get("ports", []):
                if not str(port).startswith("127.0.0.1:"):
                    errors.append(f"{label}: port {port} must be bound to 127.0.0.1")
    return errors


def check_lines(root, today):
    errors = []
    for path in files(root, "*.md"):
        count = len(path.read_text(encoding="utf-8").splitlines())
        if count > MAX_LINES:
            errors.append(f"{name(root, path)}: {count} lines (limit {MAX_LINES})")
    return errors


def guide_date(path):
    match = re.search(r"^Last verified: (\d{4}-\d{2}-\d{2})\b", path.read_text(encoding="utf-8"), re.M)
    try:
        return datetime.date.fromisoformat(match[1]) if match else None
    except ValueError:
        return None


def check_dates(root, today):
    """Every guide has a valid date and says what was not re-checked."""
    errors = []
    for path in files(root, "guides/*.md"):
        date = guide_date(path)
        if date is None:
            errors.append(f"{name(root, path)}: needs 'Last verified: YYYY-MM-DD'")
        elif date > today:
            errors.append(f"{name(root, path)}: date {date} is in the future")
        if not re.search(r"^Not re-checked: \S", path.read_text(encoding="utf-8"), re.M):
            errors.append(f"{name(root, path)}: needs a 'Not re-checked:' line")
    return errors


def check_expired(root, today):
    """Active entries and guides fail when they were last checked too long ago."""
    errors = []
    for entry in load_entries(root):
        date = entry.get("checked")
        if entry.get("status") == "active" and isinstance(date, datetime.date) \
                and (today - date).days > EXPIRED_DAYS:
            errors.append(f"{entry.get('id')}: checked {(today - date).days} days ago; "
                          "check it again, set it to unverified, or park it")
    for path in files(root, "guides/*.md"):
        date = guide_date(path)
        if date and (today - date).days > EXPIRED_DAYS:
            errors.append(f"{name(root, path)}: verified {(today - date).days} days ago")
    return errors


def check_licence(root, today):
    """The root licence is still MITNC-1.0."""
    path = root / "LICENSE"
    if not path.exists() or not path.read_text(encoding="utf-8").startswith(
            "MIT + NO CLAUDE License (MITNC-1.0)"):
        return ["LICENSE must be MITNC-1.0"]
    return []


INSTALL = "pip install -r requirements.txt"
REQUIRED_RUNS = {
    "ci.yml": [INSTALL, "python scripts/check.py", "python -m pytest -q", "python scripts/mutate.py"],
    "remote-check.yml": [INSTALL, "python scripts/check_remote.py"],
}


def check_workflow_steps(label, data):
    """The workflows run exactly the expected commands, and nothing hides a failure."""
    errors = []
    steps = [step for job in data.get("jobs", {}).values() for step in job.get("steps", [])]
    runs = [step["run"].strip() for step in steps if "run" in step]
    if runs != REQUIRED_RUNS[label]:
        errors.append(f"{label}: run steps must be exactly {REQUIRED_RUNS[label]}")
    for part in [*data.get("jobs", {}).values(), *steps]:
        if "continue-on-error" in part or "if" in part:
            errors.append(f"{label}: no 'if' or 'continue-on-error'")
    triggers = data.get("on", data.get(True)) or {}  # YAML 1.1 reads the key "on" as true.
    needed = {"ci.yml": {"push", "pull_request"}, "remote-check.yml": {"schedule", "workflow_dispatch"}}
    if not needed[label] <= set(triggers):
        errors.append(f"{label}: must be triggered by {sorted(needed[label])}")
    return errors


def check_workflows(root, today):
    """Workflows are read-only, and actions and packages are pinned."""
    errors = []
    workflows = files(root, ".github/workflows/*.yml", ".github/workflows/*.yaml")
    if not workflows:
        errors.append("no workflows found")
    present = {path.name for path in workflows}
    errors += [f"{missing}: workflow is missing" for missing in sorted(set(REQUIRED_RUNS) - present)]
    for path in workflows:
        label = name(root, path)
        data = load_yaml(path)
        if data.get("permissions") != {"contents": "read"}:
            errors.append(f"{label}: top-level permissions must be exactly 'contents: read'")
        if path.name in REQUIRED_RUNS:
            errors += check_workflow_steps(path.name, data)
        for job, spec in data.get("jobs", {}).items():
            if "permissions" in spec:
                errors.append(f"{label}: job {job} must not change the permissions")
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.match(r"\s*(-\s+)?uses:", line) and not re.search(
                    r"uses: [\w./-]+@[0-9a-f]{40} # v\d", line):
                errors.append(f"{label}: pin to a commit SHA with a version comment: {line.strip()}")
    for line in (root / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not re.fullmatch(r"[\w.-]+==[\w.]+", line.strip()):
            errors.append(f"requirements.txt: not an exact version: {line}")
    return errors


def check_rules(root, today):
    """Every rule in AGENTS.md names a check that exists, or is marked as a human judgement."""
    errors = []
    rules = [l for l in (root / "AGENTS.md").read_text(encoding="utf-8").splitlines()
             if l.startswith("- ")]
    if not rules:
        errors.append("AGENTS.md has no rules")
    for rule in rules:
        match = re.search(r"\((?:checks?: ([a-z, ]+)|human judgement)\)$", rule)
        if not match:
            errors.append(f"AGENTS.md: rule needs '(check: name)' or '(human judgement)': {rule}")
        elif match[1]:
            errors += [f"AGENTS.md: unknown check '{c.strip()}'"
                       for c in match[1].split(",") if c.strip() not in CHECKS]
    return errors


CHECKS = {
    "yaml": check_yaml,
    "schema": check_schema,
    "generated": check_generated,
    "index": check_index,
    "links": check_links,
    "svg": check_svg,
    "templates": check_templates,
    "lines": check_lines,
    "dates": check_dates,
    "expired": check_expired,
    "licence": check_licence,
    "workflows": check_workflows,
    "rules": check_rules,
}


def warnings(root, today):
    """Old or unverified entries. Parked entries are skipped."""
    result = []
    entries = [e for e in load_entries(root) if e.get("status") == "active"]
    for entry in entries:
        date = entry.get("checked")
        if isinstance(date, datetime.date) and (today - date).days > MAX_AGE_DAYS:
            result.append(f"{entry.get('id')}: checked {(today - date).days} days ago")
    for path in files(root, "guides/*.md"):
        date = guide_date(path)
        if date and (today - date).days > MAX_AGE_DAYS:
            result.append(f"{name(root, path)}: verified {(today - date).days} days ago")
    unverified = [str(e.get("id")) for e in entries if e.get("checked") is None]
    if unverified:
        result.append(f"{len(unverified)} active entries are unverified: {', '.join(unverified)}")
    return result


def run(root, today):
    """Return ({check: errors}, warnings)."""
    root = pathlib.Path(root)
    results = {}
    for check, function in CHECKS.items():
        try:
            results[check] = function(root, today)
        except (DataError, OSError, KeyError, TypeError, AttributeError, yaml.YAMLError) as exc:
            results[check] = [f"could not run: {type(exc).__name__}: {exc}"]
    try:
        notes = warnings(root, today)
    except (DataError, OSError):
        notes = []  # The schema check has already reported this.
    return results, notes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=pathlib.Path, default=ROOT)
    parser.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today())
    args = parser.parse_args(argv)
    results, notes = run(args.root, args.today)
    prefix = "::warning::" if os.environ.get("GITHUB_ACTIONS") == "true" else "warning: "
    for note in notes:
        print(prefix + note)
    for check, errors in results.items():
        print(f"{'FAIL' if errors else 'ok':4} {check}")
        for error in errors:
            print(f"     {error}")
    return 1 if any(results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
