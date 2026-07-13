import subprocess


def _run_git(*args):
    proc = subprocess.run(["git", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed (exit {proc.returncode}): {proc.stderr.strip()}"
        )


def fetch_repo_at_commit(repo_url, commit, dest_dir):
    _run_git("clone", repo_url, dest_dir)
    _run_git("-C", dest_dir, "checkout", commit)
