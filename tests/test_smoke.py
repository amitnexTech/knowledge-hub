"""Smoke tests — the package imports and advertises its version.

The real behavioural tests (search ranking, link resolution, lint rules) are
written alongside the implementation in the seeded build session.
"""
import know_hub


def test_version_present():
    assert isinstance(know_hub.__version__, str)
    assert know_hub.__version__


def test_public_modules_import():
    # These must import cleanly even though their functions are stubs —
    # a broken import would break the whole server/CLI at launch.
    from know_hub import cli, mcp_server, resolve, links, scoring  # noqa: F401
