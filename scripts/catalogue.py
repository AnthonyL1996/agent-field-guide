"""Load and validate the catalogue data. Used by render.py, check.py and check_remote.py."""

import datetime
import pathlib
import re

import yaml

STATUSES = ("active", "parked")
SCOPES = ("none", "licence", "licence+note", "page")
REQUIRED = ("id", "name", "url", "licence", "category", "use", "status",
            "checked", "checked_scope", "checked_how")
OPTIONAL = ("note", "also_in", "upstream", "licence_files")
GITHUB_REPO = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)")


class DataError(Exception):
    """The data cannot be loaded at all."""


class StrictLoader(yaml.SafeLoader):
    """SafeLoader that refuses duplicate keys instead of keeping the last one."""


def _mapping(loader, node, deep=False):
    keys = [loader.construct_object(k, deep=True) for k, _ in node.value]
    for key in keys:
        if keys.count(key) > 1:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key {key!r}", node.start_mark)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
                             lambda loader, node: _mapping(loader, node, deep=True))


def load_yaml(path):
    try:
        return yaml.load(pathlib.Path(path).read_text(encoding="utf-8"), Loader=StrictLoader)
    except (yaml.YAMLError, ValueError) as exc:
        raise DataError(f"{path}: {exc}") from exc


def load_pages(root):
    return load_yaml(pathlib.Path(root) / "data" / "_pages.yaml")


def load_entries(root):
    """Return the entries of all data files, in file order."""
    entries = []
    for path in sorted((pathlib.Path(root) / "data").glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        items = load_yaml(path)
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            raise DataError(f"{path}: expected a list of entries")
        entries.extend(items)
    if not entries:
        raise DataError("no entries found in data/")
    return entries


def github_repo(url):
    """Return 'owner/repo' if the URL is exactly a GitHub repository, else None."""
    match = GITHUB_REPO.fullmatch(url)
    return f"{match[1]}/{match[2]}" if match else None


def validate(entries, pages, today):
    """Return a list of problems with the entries."""
    errors = []
    normal, parked = set(), set()
    for page in pages:
        (parked if page["page"] == "parked" else normal).update(page["sections"])
    seen = {"id": set(), "url": set()}

    for entry in entries:
        label = entry.get("id") or entry.get("name") or "entry without id"

        def bad(message):
            errors.append(f"{label}: {message}")

        for field in REQUIRED:
            if field not in entry:
                bad(f"missing field '{field}'")
            elif field != "checked" and not (isinstance(entry[field], str) and entry[field].strip()):
                bad(f"field '{field}' must be non-empty text")
        for field in sorted(set(entry) - set(REQUIRED) - set(OPTIONAL)):
            bad(f"unknown field '{field}'")
        if any(e.startswith(f"{label}: ") for e in errors):
            continue

        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", entry["id"]):
            bad("id must be lower case with hyphens")
        if not re.fullmatch(r"https://\S+", entry["url"]):
            bad("url must start with https://")
        for field, values in seen.items():
            value = entry[field].rstrip("/").lower()
            if value in values:
                bad(f"duplicate {field} {entry[field]}")
            values.add(value)
        if not isinstance(entry.get("note", ""), str):
            bad("note must be text")
        if entry["status"] not in STATUSES:
            bad(f"status must be one of {STATUSES}")
        if entry.get("upstream", "archived") != "archived":
            bad("upstream can only be 'archived'")

        also_in = entry.get("also_in", [])
        if not isinstance(also_in, list):
            bad("also_in must be a list")
            also_in = []
        known = parked if entry["status"] == "parked" else normal
        for category in [entry["category"], *also_in]:
            if category not in known:
                bad(f"category '{category}' is not a section for {entry['status']} entries")

        checked, scope = entry["checked"], entry["checked_scope"]
        if scope not in SCOPES:
            bad(f"checked_scope must be one of {SCOPES}")
        if checked is None:
            if scope != "none":
                bad("checked is null, so checked_scope must be 'none'")
        elif type(checked) is not datetime.date:
            bad("checked must be a date (YYYY-MM-DD) or null")
        elif scope == "none":
            bad("checked_scope is 'none', so checked must be null")
        elif checked > today:
            bad(f"checked date {checked} is in the future")

        files = entry.get("licence_files")
        if github_repo(entry["url"]) is None:
            if files is not None:
                bad("licence_files is only for GitHub repositories")
        elif not isinstance(files, dict):
            bad("GitHub entries need licence_files ({} if the repository has none)")
        else:
            for path, sha in files.items():
                if not re.fullmatch(r"[0-9a-f]{40}", str(sha)):
                    bad(f"licence_files: {path} needs a 40-character blob SHA")
    return errors
