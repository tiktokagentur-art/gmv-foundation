"""A .venv symlink must stay ignored, as in the Symphony after_create hook."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_GIT = ("git", "-c", "user.name=Fiktiver Test", "-c", "user.email=fiktiv@example.invalid")


def _run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)


def _porcelain(cwd: Path) -> str:
    return _run([*_GIT, "status", "--porcelain"], cwd).stdout


def test_after_create_venv_symlink_leaves_worktree_clean(tmp_path: Path) -> None:
    """Mirror the T4 hook: clone, then link .venv, then require a clean status.

    The hook failed when .gitignore listed only ``.venv/`` (directory). A symlink
    stayed untracked and ``test -z "$(git status --porcelain)"`` aborted after_create.
    """
    source = tmp_path / "source"
    _run(
        [
            *_GIT,
            "clone",
            "--depth",
            "1",
            "--single-branch",
            "--no-tags",
            f"file://{ROOT}",
            str(source),
        ],
        tmp_path,
    )
    shutil.copyfile(ROOT / ".gitignore", source / ".gitignore")
    if _porcelain(source) != "":
        _run([*_GIT, "config", "core.hooksPath", "/dev/null"], source)
        _run([*_GIT, "add", ".gitignore"], source)
        _run([*_GIT, "commit", "-m", "gitignore under test"], source)

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    _run(
        [
            *_GIT,
            "clone",
            "--depth",
            "1",
            "--single-branch",
            "--no-tags",
            str(source),
            ".",
        ],
        workspace,
    )
    _run([*_GIT, "config", "--local", "core.hooksPath", "/dev/null"], workspace)
    assert _porcelain(workspace) == ""

    target = tmp_path / "venv"
    target.mkdir()
    (workspace / ".venv").symlink_to(target)
    assert (workspace / ".venv").is_symlink()
    assert _porcelain(workspace) == ""


def test_directory_only_pattern_does_not_ignore_venv_symlink(tmp_path: Path) -> None:
    """Document the failing pattern so it is not reintroduced alone."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _run([*_GIT, "init"], repo)
    _run([*_GIT, "config", "core.hooksPath", "/dev/null"], repo)
    (repo / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    (repo / "README").write_text("fiktiv\n", encoding="utf-8")
    _run([*_GIT, "add", ".gitignore", "README"], repo)
    _run([*_GIT, "commit", "-m", "init"], repo)
    (repo / ".venv").symlink_to(tmp_path)
    assert "?? .venv" in _porcelain(repo)

    (repo / ".gitignore").write_text(".venv\n.venv/\n", encoding="utf-8")
    _run([*_GIT, "add", ".gitignore"], repo)
    _run([*_GIT, "commit", "-m", "ignore symlink"], repo)
    assert _porcelain(repo) == ""
