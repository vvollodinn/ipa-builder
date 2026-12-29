"""Explicit, read-only checkout builds via the caller's authenticated gh CLI."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path, PurePosixPath

from ios_archive import check_output, publish, require

WORKFLOW = "ipa-builder.yml"


def workflow(project):
    require(project.is_dir(), "Provide an existing app repository directory")
    folder = project / ".github/workflows"
    require(not folder.is_symlink() and not folder.parent.is_symlink(), "Refusing symlinked .github path")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / WORKFLOW
    source = Path(__file__).resolve().parents[1] / "templates" / WORKFLOW
    with target.open("xb") as f:
        f.write(source.read_bytes())
    return {"workflow": str(target.resolve()), "next": "Review and commit this file on the default branch"}


def gh(*args, payload=None):
    raw = json.dumps(payload).encode() if payload is not None else None
    data = subprocess.check_output(["gh", *args], input=raw, timeout=300)
    return json.loads(data) if data.strip() else {}


def dispatch(repo, ref, project, scheme):
    require(project and not PurePosixPath(project).is_absolute()
            and ".." not in PurePosixPath(project).parts and "\\" not in project,
            "Specify a repository-relative POSIX path")
    request = uuid.uuid4().hex
    endpoint = f"repos/{repo}/actions/workflows/{WORKFLOW}"
    payload = {"ref": ref, "inputs": {"project": project, "scheme": scheme or "", "request": request}}
    gh("api", endpoint + "/dispatches", "--method", "POST", "--input", "-", payload=payload)
    # Match the generated title, never just the latest run on a busy branch.
    for _ in range(24):
        runs = gh("api", endpoint + "/runs?event=workflow_dispatch&per_page=100")
        for run in runs["workflow_runs"]:
            if run["display_title"] == "IPA Builder / " + request:
                return run["id"]
        time.sleep(5)
    raise ValueError(f"Dispatch sent. Check Actions for request {request} before retrying")


def cloud(repo, ref, project, scheme, output, force, run_id=None, expected_id=None, no_wait=False):
    require(re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", repo)
            and repo.split("/")[1] not in {".", ".."}, "Use --repo OWNER/REPO")
    require(shutil.which("gh"), "Install GitHub CLI and sign in with gh auth login")
    if not no_wait:
        check_output(output, force)
    if run_id is None:
        run_id = dispatch(repo, ref, project, scheme)
    require(isinstance(run_id, int) and run_id > 0, "Invalid run ID")
    url = f"https://github.com/{repo}/actions/runs/{run_id}"
    print(f"Tracking {url}", file=sys.stderr, flush=True)
    endpoint = f"repos/{repo}/actions/runs/{run_id}"
    deadline = time.monotonic() + 2400
    while True:
        job = gh("api", endpoint)
        require(job["path"].split("@")[0] == ".github/workflows/" + WORKFLOW
                and job["event"] == "workflow_dispatch", "Unrecognized workflow")
        if no_wait:
            return {"run_id": run_id, "run_url": url, "commit": job["head_sha"],
                    "status": job["status"], "conclusion": job.get("conclusion")}
        if job["status"] == "completed":
            require(job["conclusion"] == "success", f"Build {job['conclusion']}: {url}")
            break
        require(time.monotonic() < deadline, f"Timed out. Resume with --run-id {run_id}")
        time.sleep(10)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp)
        gh("run", "download", str(run_id), "--repo", repo, "--name", "unsigned-ipa",
           "--dir", str(folder.resolve()))
        ipa = folder / "App.ipa"
        checksums = folder / "SHA256SUMS.txt"
        require(all(p.is_file() and not p.is_symlink() for p in (ipa, checksums))
                and checksums.stat().st_size < 1024, "Missing or unexpected artifact")
        match = re.fullmatch(r"([0-9a-f]{64}) +App\.ipa", checksums.read_text().strip())
        require(match, "Bad artifact checksums")
        report = publish(ipa, output, force, expected_hash=match[1], expected_id=expected_id)
    return dict(report, run_url=url, commit=job["head_sha"])
