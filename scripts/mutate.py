#!/usr/bin/env python3
"""Break a copy of the repository on purpose. Each break must turn the named offline check red."""

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
IGNORE = shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache")


def replace(path, old, new):
    def change(root):
        text = (root / path).read_text(encoding="utf-8")
        assert old in text, f"mutation is out of date: {old!r} not in {path}"
        (root / path).write_text(text.replace(old, new, 1), encoding="utf-8")
    return change


def append(path, text):
    def change(root):
        with open(root / path, "a", encoding="utf-8") as handle:
            handle.write(text)
    return change


def drop_licence(root):
    path = root / "data" / "orchestrators.yaml"
    text, count = re.subn(r"^  licence: .*\n", "", path.read_text(encoding="utf-8"), count=1, flags=re.M)
    assert count == 1, "mutation is out of date: no licence line found"
    path.write_text(text, encoding="utf-8")


def age_guide(root):
    path = root / "guides" / "protocols.md"
    text, count = re.subn(r"(Last verified: )\d{4}", r"\g<1>2020", path.read_text(encoding="utf-8"), count=1)
    assert count == 1, "mutation is out of date: no date found"
    path.write_text(text, encoding="utf-8")


SVG = "assets/diagrams/inference-throughput-dark.svg"
COMPOSE = "templates/docker-compose.vllm-agent.yml"
CI = ".github/workflows/ci.yml"
REMOTE = ".github/workflows/remote-check.yml"

# (description, check that must fail, change)
MUTATIONS = [
    ("generated page edited by hand", "generated", replace("catalogue/orchestrators.md", "MIT", "BSD")),
    ("data changed without rendering", "generated", replace("data/inference.yaml", "name: colibri", "name: renamed")),
    ("dead internal link", "links", append("guides/protocols.md", "\n[gone](no-such-page.md)\n")),
    ("dead heading link", "links", append("guides/protocols.md", "\n[gone](integrations.md#no-such-heading)\n")),
    ("missing licence field", "schema", drop_licence),
    ("check date in the future", "schema", replace("data/inference.yaml", "checked: 2026-", "checked: 2999-")),
    ("duplicate YAML key", "yaml", append("data/inference.yaml", "  status: active\n")),
    ("malformed SVG", "svg", replace(SVG, "</svg>", "")),
    ("page missing from README.md", "index", replace("README.md", "(guides/protocols.md)", "(guides/integrations.md)")),
    ("page missing from llms.txt", "index", replace("llms.txt", "(guides/protocols.md)", "(guides/integrations.md)")),
    ("port open to the network", "templates", replace(COMPOSE, "127.0.0.1:8000:8000", "8000:8000")),
    ("guide too long", "lines", append("guides/protocols.md", "\nline" * 100)),
    ("guide without a date", "dates", replace("guides/protocols.md", "Last verified:", "Verified:")),
    ("action not pinned", "workflows", replace(CI, "@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1", "@v7")),
    ("workflow with write access", "workflows", replace(CI, "contents: read", "contents: write")),
    ("remote check failure hidden", "workflows", replace(REMOTE, "check_remote.py\n", "check_remote.py || true\n")),
    ("schedule removed", "workflows", replace(REMOTE, '  schedule:\n    - cron: "17 5 * * 1"\n', "")),
    ("test step removed", "workflows", replace(CI, "      - run: python -m pytest -q\n", "")),
    ("unpinned package in a workflow", "workflows", replace(CI, "requirements.txt\n", "requirements.txt requests\n")),
    ("root licence replaced", "licence", replace("LICENSE", "MIT + NO CLAUDE License (MITNC-1.0)", "MIT License")),
    ("old guide", "expired", age_guide),
    ("rule without a check", "rules", append("AGENTS.md", "- Be excellent.\n")),
]


def failing_checks(root):
    # The copy's own script runs, so the test covers exactly what CI runs.
    run = subprocess.run([sys.executable, str(root / "scripts" / "check.py")],
                         capture_output=True, text=True)
    failed = set(re.findall(r"^FAIL (\S+)", run.stdout, re.M))
    if (run.returncode != 0) != bool(failed):
        raise SystemExit(f"check.py broke:\n{run.stdout}{run.stderr}")
    return failed


def main():
    survived = 0
    with tempfile.TemporaryDirectory() as temp:
        clean = pathlib.Path(temp) / "clean"
        shutil.copytree(ROOT, clean, ignore=IGNORE)
        if failed := failing_checks(clean):
            print(f"The unchanged repository already fails: {sorted(failed)}")
            return 1
        for number, (description, expected, change) in enumerate(MUTATIONS):
            copy = pathlib.Path(temp) / str(number)
            shutil.copytree(clean, copy, ignore=IGNORE)
            change(copy)
            caught = expected in failing_checks(copy)
            survived += not caught
            print(f"{'caught  ' if caught else 'SURVIVED'} {expected:10} {description}")
    print(f"{len(MUTATIONS) - survived} of {len(MUTATIONS)} breaks caught")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
