import subprocess


def fetch_repo_at_commit(repo_url, commit, dest_dir):
    subprocess.run(["git", "clone", repo_url, dest_dir],
                   check=True, capture_output=True, text=True)
    subprocess.run(["git", "-C", dest_dir, "checkout", commit],
                   check=True, capture_output=True, text=True)
