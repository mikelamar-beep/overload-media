#!/usr/bin/env python3
"""Add up this month's GitHub Actions minutes on Mike's private repos (public repos are free).

Usage: python3 usage/github_minutes.py repo [repo ...]     (needs an authenticated gh with access to each repo)
Each job rounds up to a whole minute; macOS counts 10x and Windows 2x against the included minutes.
"""
import concurrent.futures as cf, json, math, subprocess, sys
from datetime import datetime, timezone

OWNER = "mikelamar-beep"
MONTH = datetime.now(timezone.utc).strftime("%Y-%m-01")

def gh(path, *a):
    for _ in range(3):
        o = subprocess.run(["gh", "api", *a, path], capture_output=True, text=True)
        if o.returncode == 0:
            return o.stdout
    raise RuntimeError(f"gh api {path}: {o.stderr[:200]}")

def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

def jobs(a):
    repo, run = a
    total = 0
    for j in json.loads(gh(f"repos/{OWNER}/{repo}/actions/runs/{run}/jobs?filter=all&per_page=100"))["jobs"]:
        if j["started_at"] and j["completed_at"]:
            lab = " ".join(j["labels"])
            m = math.ceil(max(0, (ts(j["completed_at"]) - ts(j["started_at"])).total_seconds()) / 60)
            total += m * (10 if "mac" in lab else 2 if "windows" in lab else 1)
    return repo, total

if __name__ == "__main__":
    todo, by, failed = [], {}, []
    for repo in sys.argv[1:]:
        try:
            ids = gh(f"repos/{OWNER}/{repo}/actions/runs?created=%3E%3D{MONTH}&per_page=100", "--paginate",
                     "--jq", ".workflow_runs[].id").split()
            by[repo] = 0
            todo += [(repo, i) for i in ids]
        except RuntimeError:
            failed.append(repo)
    with cf.ThreadPoolExecutor(8) as ex:
        for repo, m in ex.map(jobs, todo):
            by[repo] += m
    print(json.dumps({"month": MONTH, "minutes": sum(by.values()), "by_repo": by, "not_read": failed}))
