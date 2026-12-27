import copy
import datetime
import pathlib

import pytest

import check
import render
from catalogue import DataError, load_pages, load_yaml, validate

FIXTURES = pathlib.Path(__file__).parent / "fixtures"
PAGES = load_pages(check.ROOT)
TODAY = datetime.date(2026, 12, 27)


@pytest.fixture
def entries():
    return copy.deepcopy(load_yaml(FIXTURES / "entries.yaml"))


def errors(entries):
    return "\n".join(validate(entries, PAGES, TODAY))


def test_repository_passes(repo):
    results, _ = check.run(repo, datetime.date.today())
    assert not any(results.values()), results


def test_valid_entries(entries):
    assert errors(entries) == ""


@pytest.mark.parametrize("field", ["id", "url", "licence", "category", "use", "status",
                                   "checked", "checked_scope", "checked_how"])
def test_missing_field(entries, field):
    del entries[0][field]
    assert f"missing field '{field}'" in errors(entries)


@pytest.mark.parametrize("change, message", [
    ({"licence": " "}, "'licence' must be non-empty"),
    ({"licnce": "MIT"}, "unknown field 'licnce'"),
    ({"status": "dead"}, "status must be one of"),
    ({"category": "nonsense"}, "is not a section"),
    ({"category": "banking"}, "is not a section for active"),
    ({"checked": datetime.date(2026, 12, 28)}, "in the future"),
    ({"checked": "yesterday"}, "must be a date"),
    ({"checked": None}, "checked_scope must be 'none'"),
    ({"checked_scope": "none"}, "checked must be null"),
    ({"url": "http://example.com"}, "must start with https://"),
    ({"url": "https://example.com/TOOL/"}, "duplicate url"),
    ({"licence_files": {"LICENSE": "abc"}}, "40-character"),
    ({"licence_files": None}, "need licence_files"),
])
def test_bad_values(entries, change, message):
    entries[0].update(change)
    assert message in errors(entries)


def test_duplicate_key_is_refused(tmp_path):
    path = tmp_path / "x.yaml"
    path.write_text("a: 1\na: 2\n")
    with pytest.raises(DataError, match="duplicate key"):
        load_yaml(path)


def test_render_separates_parked_and_escapes_pipes(entries):
    pages = render.render(entries, PAGES)
    assert "Example tool" in pages["catalogue/inference.md"]
    assert "a \\| pipe" in pages["catalogue/inference.md"]
    assert "Example site" in pages["catalogue/parked.md"]
    assert not any("Example site" in text for name, text in pages.items() if name != "catalogue/parked.md")


def test_render_shows_what_was_checked(entries):
    pages = render.render(entries, PAGES)
    assert "2026-12-01 (licence) |" in pages["catalogue/inference.md"]
    assert "| unverified |" in pages["catalogue/parked.md"]


def test_every_entry_is_on_a_page():
    entries = render.load_entries(check.ROOT)
    pages = render.render(entries, PAGES)
    for entry in entries:
        assert any(f"]({entry['url']})" in text for text in pages.values()), entry["id"]


def test_old_entries_warn_but_do_not_fail(repo, monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    path = repo / "data" / "inference.yaml"
    path.write_text((FIXTURES / "entries.yaml").read_text())
    entries = render.load_entries(repo)
    for name, text in render.render(entries, load_pages(repo)).items():
        (repo / name).write_text(text)
    assert check.main(["--root", str(repo), "--today", "2027-03-01"]) == 0
    assert "example-tool: checked" not in capsys.readouterr().out  # 90 days
    assert check.main(["--root", str(repo), "--today", "2027-03-02"]) == 0
    out = capsys.readouterr().out
    assert "example-tool: checked 91 days ago" in out
    assert "example-site" not in out  # parked


def test_expired_entries_fail_after_180_days(entries, repo, monkeypatch):
    checked = entries[0]["checked"]
    monkeypatch.setattr(check, "load_entries", lambda root: entries)
    monkeypatch.setattr(check, "files", lambda root, *patterns: [])
    assert check.check_expired(repo, checked + datetime.timedelta(days=180)) == []
    assert "181 days ago" in check.check_expired(repo, checked + datetime.timedelta(days=181))[0]


def test_broken_data_fails_instead_of_crashing(repo):
    (repo / "data" / "inference.yaml").write_text("- [unclosed\n")
    results, _ = check.run(repo, TODAY)
    assert results["schema"] and results["yaml"] and results["generated"]


def test_links_in_code_are_ignored(repo):
    with open(repo / "guides" / "protocols.md", "a") as handle:
        handle.write("\n`[x](gone.md)`\n\n```\n[y](gone.md)\n```\n")
    assert check.check_links(repo, TODAY) == []


def test_link_out_of_the_repository_fails(repo):
    with open(repo / "guides" / "protocols.md", "a") as handle:
        handle.write("\n[up](../../)\n")
    assert "leaves the repository" in check.check_links(repo, TODAY)[0]


def test_unpinned_package_fails(repo):
    with open(repo / "requirements.txt", "a") as handle:
        handle.write("requests>=2\n")
    assert "not an exact version" in check.check_workflows(repo, TODAY)[0]


def test_unknown_check_name_in_rules_fails(repo):
    with open(repo / "AGENTS.md", "a") as handle:
        handle.write("- A rule. (check: imaginary)\n")
    assert check.check_rules(repo, TODAY) == ["AGENTS.md: unknown check 'imaginary'"]
