import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def _run_git(args, capture_output=True, check=False):
    cmd = ["git"] + args
    return subprocess.run(cmd, capture_output=capture_output, text=True)


def verify_repo(url: str) -> dict:
    """Verify the repository at `url` meets the spec.

    Returns a dict with keys: is_git, has_main, has_feature, file1_in_main, ok
    """
    result = {
        "is_git": False,
        "has_main": False,
        "has_feature": False,
        "file1_in_main": False,
        "ok": False,
    }

    # Check remote refs
    try:
        proc = _run_git(["ls-remote", "--heads", url])
    except FileNotFoundError:
        raise RuntimeError("git is not installed or not found in PATH")

    if proc.returncode != 0:
        return result

    result["is_git"] = True

    refs = proc.stdout.splitlines()
    heads = [line.split()[-1] for line in refs if line.strip()]
    if "refs/heads/main" in heads:
        result["has_main"] = True
    if "refs/heads/feature" in heads:
        result["has_feature"] = True

    # Check file1.txt exists in main by cloning shallow main
    if result["has_main"]:
        tmpdir = tempfile.mkdtemp(prefix="autograde_clone_")
        try:
            proc = _run_git(["clone", "--depth", "1", "--branch", "main", url, tmpdir])
            if proc.returncode == 0:
                p = Path(tmpdir) / "file1.txt"
                result["file1_in_main"] = p.exists()
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    result["ok"] = all([result["is_git"], result["has_main"], result["has_feature"], result["file1_in_main"]])
    return result


def main():
    parser = argparse.ArgumentParser(description="Verify autograde repository spec")
    parser.add_argument("repo_url", help="Repository URL to check")
    parser.add_argument("--json", action="store_true", help="Print JSON result")
    args = parser.parse_args()

    res = verify_repo(args.repo_url)
    if args.json:
        print(json.dumps(res))
    else:
        for k, v in res.items():
            print(f"{k}: {v}")

    raise SystemExit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
