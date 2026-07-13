import subprocess

import pytest

from orchestrator.repo_fetch import fetch_repo_at_commit


def _git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True,
                   capture_output=True, text=True)


def _make_source_repo(path):
    path.mkdir()
    subprocess.run(["git", "init", str(path)], check=True, capture_output=True)
    _git(str(path), "config", "user.email", "t@t.co")
    _git(str(path), "config", "user.name", "t")
    (path / "marker.txt").write_text("v1")
    _git(str(path), "add", "-A")
    _git(str(path), "commit", "-m", "v1")
    sha1 = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"],
                          check=True, capture_output=True, text=True).stdout.strip()
    (path / "marker.txt").write_text("v2")
    _git(str(path), "add", "-A")
    _git(str(path), "commit", "-m", "v2")
    return sha1


def test_fetch_checks_out_the_pinned_commit(tmp_path):
    src = tmp_path / "src"
    sha1 = _make_source_repo(src)
    dest = tmp_path / "dest"
    fetch_repo_at_commit(str(src), sha1, str(dest))
    # dest is pinned to v1, not the later v2 HEAD
    assert (dest / "marker.txt").read_text() == "v1"


def test_fetch_error_includes_git_stderr(tmp_path):
    src = tmp_path / "src"
    _make_source_repo(src)
    dest = tmp_path / "dest"
    with pytest.raises(RuntimeError) as exc:
        fetch_repo_at_commit(str(src), "0" * 40, str(dest))
    # the git stderr (mentioning the bad ref) is surfaced, not swallowed
    assert "0000000000000000000000000000000000000000" in str(exc.value) or "reference" in str(exc.value).lower()
