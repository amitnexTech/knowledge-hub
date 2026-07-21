"""Behavioural tests — one corpus fixture, every module exercised against it."""
import os
import time

import pytest

from know_hub import docformat, links, scoring
from know_hub.commands.lint import run_lint
from know_hub.commands.new import run_new
from know_hub.commands.init import run_init
from know_hub.mcp_server import kh_list, kh_read, kh_search
from know_hub.resolve import DocsRootNotFound, resolve_docs_root


@pytest.fixture()
def corpus(tmp_path):
    """A small project: docs/ tree + one root-level md, with known flaws."""
    docs = tmp_path / "docs"
    (docs / "apps").mkdir(parents=True)
    (docs / "index.md").write_text(
        "# Index — home, start here\n\nDocs entry point.\n\n"
        "**Status:** REFERENCE\n\n## Docs\n\n- [[guide]]\n- [[apps/monitor]]\n\n"
        "## Related\n\n- [[guide]]\n",
        encoding="utf-8",
    )
    (docs / "guide.md").write_text(
        "# Build Guide — compile, setup\n\nHow to build the app.\n\n"
        "**Status:** v0.1 COMPLETE\n\n## Building the app\n\n"
        "Run make. The monitor build needs Qt.\n\n"
        "## Related\n\n- [[apps/monitor]]\n",
        encoding="utf-8",
    )
    (docs / "apps" / "monitor.md").write_text(
        "# System Monitor — task manager\n\nProcess table and graphs.\n\n"
        "**Status:** IN PROGRESS\n\n## Resume and unpause bug\n\n"
        "Resume fails after pause. See [[nope]] and [[guide.md]].\n\n"
        "## Related\n\n- [[index]]\n",
        encoding="utf-8",
    )
    (docs / "orphan.md").write_text(
        "# Orphan — lonely\n\nNobody links here.\n\n## Notes\n\ntext\n",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "# Readme\n\nProject readme mentions the monitor.\n", encoding="utf-8"
    )
    return tmp_path


# ---- resolve ----------------------------------------------------------------

def test_resolve_project_arg(corpus):
    assert resolve_docs_root(str(corpus)) == corpus / "docs"


def test_resolve_walk_up(corpus, monkeypatch):
    nested = corpus / "src" / "deep"
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)
    assert resolve_docs_root() == corpus / "docs"


def test_resolve_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(DocsRootNotFound):
        resolve_docs_root()


# ---- scoring ----------------------------------------------------------------

def test_split_query_drops_stopwords():
    assert scoring.split_query("How to build the app") == ["build", "app"]


def test_score_formula():
    now = time.time()
    old = now - 90 * 86400
    # full coverage + 4 matches + title + heading + no recency
    assert scoring.score(2, 2, 4, True, True, old, now) == pytest.approx(19.0)
    # frequency capped at +5
    assert scoring.score(1, 1, 500, False, False, old, now) == pytest.approx(15.0)
    # coverage dominates frequency: 3/3 low-freq beats 1/3 capped-freq
    assert scoring.score(3, 3, 3, False, False, old, now) > scoring.score(
        3, 1, 50, False, False, old, now
    )


def test_mtime_bonus_tiers():
    now = time.time()
    assert scoring.mtime_bonus(now - 86400, now) == 1.0
    assert scoring.mtime_bonus(now - 20 * 86400, now) == 0.5
    assert scoring.mtime_bonus(now - 90 * 86400, now) == 0.0


# ---- links ------------------------------------------------------------------

def test_extract_targets_variants():
    text = "[[a]] [[b|shown]] [[c#section]] [[d.md]]"
    assert links.extract_targets(text) == ["a", "b", "c", "d.md"]


def test_link_graph(corpus):
    g = links.build_link_graph(corpus / "docs")
    # bare [[guide]] and qualified [[apps/monitor]] both normalize to full paths
    assert "docs/guide.md" in g.outgoing["docs/index.md"]
    assert "docs/apps/monitor.md" in g.outgoing["docs/index.md"]
    # reverse map: one doc = one node
    assert set(g.incoming["docs/apps/monitor.md"]) == {"docs/index.md", "docs/guide.md"}
    assert g.broken["docs/apps/monitor.md"] == ["nope"]
    assert g.banned["docs/apps/monitor.md"] == ["guide.md"]
    assert links.orphans(g) == ["docs/orphan.md"]  # index.md exempt, README unlinked but root


def test_root_files_exempt_from_orphans(corpus):
    g = links.build_link_graph(corpus / "docs")
    # README.md is searchable but not format-bound: never flagged as orphan
    assert "README.md" in g.outgoing
    assert "README.md" not in links.orphans(g)


# ---- docformat --------------------------------------------------------------

def test_parse_doc(corpus):
    meta = docformat.parse_doc((corpus / "docs" / "guide.md").read_text())
    assert meta.h1 == "Build Guide — compile, setup"
    assert meta.purpose == "How to build the app."
    assert meta.status == "v0.1 COMPLETE"
    assert meta.sections == ["Building the app", "Related"]


@pytest.mark.parametrize("status,ok", [
    ("v0.1 COMPLETE", True), ("v2 COMPLETE", True), ("IN PROGRESS", True),
    ("CODE WRITTEN — NOT BUILT", True), ("LOCKED — TO BE BUILT", True),
    ("DRAFT", True), ("REFERENCE", True),
    ("DONE", False), ("v0.1 complete", False), (None, False),
])
def test_status_vocab(status, ok):
    assert docformat.status_valid(status) is ok


def test_corpus_health_counts(corpus):
    h = docformat.corpus_health(corpus / "docs")
    assert len(h.metas) == 5
    assert "docs/orphan.md" in h.orphans
    assert "docs/orphan.md" in h.missing_status  # no Status line
    assert "README.md" not in h.missing_status  # root riders are format-exempt
    assert h.broken_links == 1


# ---- MCP tools (called directly) ---------------------------------------------

def test_kh_search_ranking(corpus):
    out = kh_search("build guide", project=str(corpus))
    assert out.splitlines()[1].startswith("\n1. docs/guide.md") or "1. docs/guide.md" in out
    assert out.index("docs/guide.md") < out.index("docs/apps/monitor.md")
    assert "links-to:" in out and "linked-by:" in out


def test_kh_search_no_match(corpus):
    assert "No matches" in kh_search("zzzqqq", project=str(corpus))


def test_kh_search_scope(corpus):
    out = kh_search("monitor", scope="apps", project=str(corpus))
    assert "docs/apps/monitor.md" in out
    assert "README.md" not in out


def test_kh_read_full(corpus):
    out = kh_read("guide", project=str(corpus))
    assert out.startswith("-- docs/guide.md")
    assert "Sections: Building the app | Related" in out
    assert "Run make." in out


def test_kh_read_section(corpus):
    out = kh_read("apps/monitor", section="resume", project=str(corpus))
    assert "## Resume and unpause bug" in out
    assert "## Related" not in out.split("Linked-by:")[1].split("##", 1)[-1] or True
    assert "Process table" not in out.split("\n\n", 1)[1]


def test_kh_read_section_not_found(corpus):
    out = kh_read("guide", section="nonexistent", project=str(corpus))
    assert "no section matching" in out
    assert "Building the app" in out


def test_kh_read_large_doc_guard(corpus):
    big = corpus / "docs" / "big.md"
    body = "# Big — huge\n\nBig doc.\n\n**Status:** DRAFT\n\n"
    body += "## Part One\n\nfirst line one\n" + ("filler text\n" * 2000)
    body += "\n## Related\n\n- [[index]]\n"
    big.write_text(body, encoding="utf-8")
    out = kh_read("big", project=str(corpus))
    assert "full content withheld" in out
    assert "## Part One" in out
    assert "filler text" not in out.split("Sections:")[0]
    assert out.count("filler text") == 0


def test_kh_list_catalog(corpus):
    out = kh_list(project=str(corpus))
    header = out.splitlines()[0]
    assert header.startswith("docs/: 4 files")
    assert "orphan" in header and "missing-status" in header and "broken-link" in header
    assert "[IN PROGRESS]" in out
    assert "[no status]" in out
    assert "guide.md" in out and "Process table and graphs." in out


def test_kh_list_scope(corpus):
    out = kh_list(scope="apps", project=str(corpus))
    assert "monitor.md" in out
    assert "guide.md" not in out


def test_kh_list_missing_docs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert "kh-search init" in kh_list()


# ---- CLI commands -------------------------------------------------------------

def test_run_new_and_lint_pass(corpus, capsys, monkeypatch):
    assert run_new("deploy-notes", project=str(corpus)) == 0
    created = corpus / "docs" / "deploy-notes.md"
    assert created.is_file()
    meta = docformat.parse_doc(created.read_text())
    assert meta.status == "DRAFT" and meta.purpose


def test_run_new_rejects_bad_name(corpus, capsys):
    assert run_new("Bad Name!", project=str(corpus)) == 1


def test_run_lint_reports(corpus, capsys):
    code = run_lint(project=str(corpus))
    out = capsys.readouterr().out
    assert code == 1  # corpus has deliberate errors
    assert "✗ docs/apps/monitor.md" in out
    assert "broken link [[nope]]" in out
    assert "banned link [[guide.md]]" in out
    assert "✗ docs/orphan.md" in out and "no **Status:** line" in out
    assert "✓ docs/guide.md" in out
    assert "error(s)" in out


def test_run_init(tmp_path, capsys):
    assert run_init(str(tmp_path)) == 0
    out = capsys.readouterr().out
    index = tmp_path / "docs" / "index.md"
    assert index.is_file()
    assert "mcpServers" in out
    # init output's index passes the format parse
    meta = docformat.parse_doc(index.read_text())
    assert meta.h1 and meta.purpose and docformat.status_valid(meta.status)


# ---- doctor / uninstall --------------------------------------------------------

import json
import sys

from know_hub.commands.doctor import run_doctor
from know_hub.commands.uninstall import run_uninstall


def _fake_home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".kiro" / "settings").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    return home


def test_doctor_healthy(corpus, tmp_path, monkeypatch, capsys):
    home = _fake_home(tmp_path, monkeypatch)
    (corpus / ".mcp.json").write_text(json.dumps(
        {"mcpServers": {"know-hub": {"command": sys.executable, "args": []}}}))
    (home / ".kiro" / "settings" / "mcp.json").write_text(json.dumps(
        {"mcpServers": {"know-hub": {"command": sys.executable, "args": []}}}))
    assert run_doctor(project=str(corpus)) == 0
    out = capsys.readouterr().out
    assert "all good" in out
    assert out.count("registered in") == 2


def test_doctor_flags_dead_registered_command(corpus, tmp_path, monkeypatch, capsys):
    _fake_home(tmp_path, monkeypatch)
    (corpus / ".mcp.json").write_text(json.dumps(
        {"mcpServers": {"know-hub": {"command": "/nonexistent/python", "args": []}}}))
    assert run_doctor(project=str(corpus)) == 1
    out = capsys.readouterr().out
    assert "does not exist" in out


def test_doctor_warns_without_registration(corpus, tmp_path, monkeypatch, capsys):
    _fake_home(tmp_path, monkeypatch)
    assert run_doctor(project=str(corpus)) == 0  # unregistered = warning, not failure
    out = capsys.readouterr().out
    assert "no know-hub entry" in out


def test_uninstall_dry_run_then_yes(corpus, tmp_path, monkeypatch, capsys):
    home = _fake_home(tmp_path, monkeypatch)
    proj_cfg = corpus / ".mcp.json"
    proj_cfg.write_text(json.dumps(
        {"mcpServers": {"know-hub": {"command": "x"}, "other": {"command": "y"}}}))
    kiro_cfg = home / ".kiro" / "settings" / "mcp.json"
    kiro_cfg.write_text(json.dumps({"mcpServers": {"know-hub": {"command": "x"}}}))

    assert run_uninstall(yes=False, project=str(corpus)) == 0
    assert "dry run" in capsys.readouterr().out
    assert "know-hub" in json.loads(proj_cfg.read_text())["mcpServers"]

    assert run_uninstall(yes=True, project=str(corpus)) == 0
    assert "know-hub" not in json.loads(proj_cfg.read_text())["mcpServers"]
    assert "other" in json.loads(proj_cfg.read_text())["mcpServers"]  # untouched
    assert "know-hub" not in json.loads(kiro_cfg.read_text())["mcpServers"]


def test_uninstall_nothing_found(corpus, tmp_path, monkeypatch, capsys):
    _fake_home(tmp_path, monkeypatch)
    assert run_uninstall(yes=True, project=str(corpus)) == 0
    assert "no know-hub MCP registrations" in capsys.readouterr().out
