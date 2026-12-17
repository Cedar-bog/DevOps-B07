"""E14 controller. Real Docker operations run on the A07 Linux Docker host only.

Configuration contains public inputs only. Authentication is injected into this
process by the operator; this module never reads .env or credential files.
Preflight failures are evidence, not successful E14 acceptance.
"""

from __future__ import annotations

import argparse
import base64
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "fixtures/e14/shipping.json"
CONFIG_KEYS = {
    "schema_version", "repository", "configuration_id", "build", "verify", "recheck",
    "a07_url", "draft_url", "repair_url", "timeouts", "analysis_image_prefix", "a07_verify_incremental",
}
AUTH_NAMES = ("A07_API_TOKEN", "LLM_API_URL", "LLM_API_KEY", "LLM_MODEL")


class E14Error(RuntimeError):
    pass


def save(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def public_url(value: object, *, optional=False) -> str | None:
    if optional and value is None:
        return None
    if not isinstance(value, str):
        raise E14Error("API URL must be a public URL or loopback HTTP URL")
    p = urllib.parse.urlsplit(value)
    if p.username or p.password or p.query or p.fragment or "/read/" in p.path:
        raise E14Error("API URLs must not contain credentials or private reader prefixes")
    if not p.hostname or (p.scheme != "https" and not (
        p.scheme == "http" and p.hostname in {"127.0.0.1", "localhost", "::1"}
    )):
        raise E14Error("Use HTTPS, or HTTP for a loopback API on the execution server")
    return value.rstrip("/")


def load_config(path: Path, environ=None) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != CONFIG_KEYS:
        raise E14Error("Unexpected config fields; credential fields are not allowed")
    if cfg["schema_version"] != "b07-e14-1":
        raise E14Error("Unsupported E14 config version")
    repo = cfg["repository"]
    if not isinstance(repo, dict) or set(repo) != {"url", "base_commit", "target_commit"}:
        raise E14Error("Repository requires URL and full base/target SHA")
    public_url(repo["url"])
    if any(not isinstance(repo[k], str) or not re.fullmatch("[0-9a-f]{40}", repo[k])
           for k in ("base_commit", "target_commit")):
        raise E14Error("Repository commits must be complete lowercase SHA values")
    if cfg["build"] != {"command": "make app", "clean_command": "make clean", "workdir": "/app"}:
        raise E14Error("This E14 profile is the audited root-level shipping Make project")
    if type(cfg["a07_verify_incremental"]) is not bool:
        raise E14Error("Incremental comparison setting must be boolean")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*", cfg["analysis_image_prefix"]):
        raise E14Error("Invalid analysis image prefix")
    for key in ("draft", "detection", "repair", "poll"):
        if type(cfg["timeouts"].get(key)) is not int or cfg["timeouts"][key] < 1:
            raise E14Error("Timeouts must be positive integer seconds")
    if cfg["timeouts"]["detection"] > 900:
        raise E14Error("A07 detection timeout must not exceed 900 seconds")
    env = os.environ if environ is None else environ
    for key, override in [("a07_url", "A07_URL"), ("draft_url", "B07_DRAFT_URL"), ("repair_url", "B07_REPAIR_URL")]:
        cfg[key] = public_url(env.get(override) or cfg[key], optional=key != "a07_url")
    return cfg


def preflight(cfg: dict, *, environ=None, checkout: Path | None = None, same_docker_host=False) -> dict:
    env = os.environ if environ is None else environ
    # The B07 Python APIs have no Basic auth on loopback. HTTPS gateways may add it.
    required = list(AUTH_NAMES)
    if any(env.get(name) for name in ("B07_USER", "B07_PASSWORD")) or any(
            urllib.parse.urlsplit(cfg[key] or "").scheme == "https" for key in ("draft_url", "repair_url")):
        required.extend(("B07_USER", "B07_PASSWORD"))
    checks = {"credential_present": {name: bool(env.get(name)) for name in required},
              "draft_endpoint_configured": bool(cfg["draft_url"]),
              "repair_endpoint_configured": bool(cfg["repair_url"]),
              "linux_execution_host": sys.platform == "linux",
              "docker_cli_available": shutil.which("docker") is not None,
              "a07_same_docker_host_confirmed": same_docker_host,
              "a07_worker_checkout_present": bool(checkout and (checkout / "lab/labs/e11e12/api.py").is_file())}
    missing = [name for name, present in checks["credential_present"].items() if not present]
    for name, present in checks.items():
        if name != "credential_present" and not present:
            missing.append(name)
    return {"status": "READY" if not missing else "BLOCKED", "checks": checks,
            "missing": missing, "scope": "process environment presence only; no credential files read"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, base: str, headers=None):
        self.base, self.headers = base.rstrip("/"), headers or {}
        self.opener = urllib.request.build_opener(NoRedirect)

    def call(self, path, payload=None, *, headers=None):
        request = urllib.request.Request(
            self.base + path, data=json.dumps(payload).encode() if payload is not None else None,
            headers={**self.headers, **(headers or {}), "Content-Type": "application/json"},
        )
        try:
            with self.opener.open(request, timeout=45) as response:
                return response.read(), {**{k.lower(): v for k, v in response.headers.items()}, "status-code": response.status}
        except urllib.error.HTTPError as exc:
            # Do not echo URLs, headers, credentials or an untrusted error body.
            raise E14Error(f"HTTP_{exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise E14Error("HTTP_TRANSPORT_FAILED") from None

    def job(self, endpoint, payload, folder: Path, timeout: int, *, headers=None):
        folder.mkdir(parents=True, exist_ok=False)
        save(folder / "request.json", payload)
        raw, response_headers = self.call(endpoint, payload, headers=headers)
        if response_headers.get("status-code") != 202:
            raise E14Error("SUBMIT_DID_NOT_RETURN_202")
        job = json.loads(raw)
        save(folder / "submit.json", job)
        deadline = time.monotonic() + timeout
        while job.get("status") in {"QUEUED", "RUNNING"}:
            if time.monotonic() >= deadline:
                raise E14Error("POLL_TIMEOUT_REMOTE_STATE_NOT_CONFIRMED")
            time.sleep(1)
            job = json.loads(self.call("/v1/jobs/" + job["job_id"])[0])
            save(folder / "state.json", job)
        save(folder / "state.json", job)
        if job.get("trace_id") != payload["trace_id"]:
            raise E14Error("TRACE_MISMATCH")
        if job.get("job_type") != payload["job_type"] or job.get("schema_version") != "1.0":
            raise E14Error("JOB_TYPE_MISMATCH")
        if job.get("status") != "SUCCEEDED":
            raise E14Error("UPSTREAM_" + str(job.get("status")))
        actual = job.get("input") or {}
        for field in ("repository", "commit", "base_commit", "configuration_id", "environment", "baseline"):
            if field in payload["input"] and actual.get(field) != payload["input"][field]:
                raise E14Error("SOURCE_IDENTITY_MISMATCH")
        return job


def download(client: Client, metadata: dict, directory: Path, job_id: str):
    directory.mkdir(parents=True, exist_ok=True)
    entries = []
    if set(metadata) != {"cache.json", "report.json", "evidence.tar.gz"}:
        raise E14Error("UNEXPECTED_ARTIFACT_SET")
    for name, item in metadata.items():
        if name not in {"cache.json", "report.json", "evidence.tar.gz"}:
            raise E14Error("UNEXPECTED_ARTIFACT_NAME")
        uri = item["uri"]
        if uri != f"artifact://pair07/{job_id}/{name}" or not re.fullmatch(r"job-[0-9a-f]{32}", job_id):
            raise E14Error("UNEXPECTED_ARTIFACT_URI")
        raw, headers = client.call("/v1/artifacts/" + uri.removeprefix("artifact://"))
        digest = sha(raw)
        if item["sha256"] != digest or headers.get("x-artifact-sha256") != digest:
            raise E14Error("ARTIFACT_HASH_MISMATCH")
        if item.get("bytes") != len(raw):
            raise E14Error("ARTIFACT_SIZE_MISMATCH")
        (directory / name).write_bytes(raw)
        entries.append({"name": name, "uri": uri, "sha256": digest, "bytes": len(raw)})
    save(directory / "verified-manifest.json", entries)


def detection_input(cfg, image, commit):
    expected = cfg["verify"]["base_expected_output" if commit == cfg["repository"]["base_commit"] else "target_expected_output"]
    # A successful exit alone does not prove the required business output.
    verify = ("actual=$(" + cfg["verify"]["command"] + ") && printf '%s\\n' \"$actual\" && "
              "test \"$actual\" = " + shlex.quote(expected))
    return {"repository": {"url": cfg["repository"]["url"], "commit": commit}, "commit": commit,
            "environment": {"image": image, "project_root": "/workspace/project"},
            "build": {"clean_command": "make clean", "build_command": "make app",
                      "verify_command": verify, "timeout_seconds": cfg["timeouts"]["detection"]},
            "configuration_id": cfg["configuration_id"], "defined_by": "A07"}


def incremental_input(cfg, image, full):
    data = detection_input(cfg, image, cfg["repository"]["target_commit"])
    cache = full["output"]["artifacts"]["cache.json"]
    data.update(base_commit=cfg["repository"]["base_commit"], baseline={
        "commit": cfg["repository"]["base_commit"], "configuration_id": cfg["configuration_id"],
        "actual_graph_uri": cache["uri"], "sha256": cache["sha256"],
    })
    if cfg["a07_verify_incremental"]:
        data["verify"] = True
    return data


def command(args, *, cwd: Path, log: Path, timeout=900):
    # Project commands get no service authentication environment.
    env = {k: v for k, v in os.environ.items() if k in {"PATH", "HOME", "LANG", "TMPDIR", "SystemRoot"}}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    try:
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_bytes((exc.stdout or b"") + (exc.stderr or b""))
        raise E14Error("LOCAL_COMMAND_TIMED_OUT") from None
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("ab") as stream:
        stream.write(result.stdout + result.stderr)
    if result.returncode:
        raise E14Error("LOCAL_COMMAND_FAILED")
    return result.stdout.decode("utf-8", errors="replace").strip()


def build_analysis(cfg, dockerfile: str, trace: str, out: Path):
    workspace = out / "environment-source"
    command(["git", "clone", "--no-checkout", "--", cfg["repository"]["url"], str(workspace)],
            cwd=out, log=out / "environment.log", timeout=300)
    command(["git", "checkout", "--detach", cfg["repository"]["target_commit"]],
            cwd=workspace, log=out / "environment.log", timeout=60)
    draft_image = cfg["analysis_image_prefix"] + ":" + trace + "-draft"
    analysis_image = cfg["analysis_image_prefix"] + ":" + trace
    (workspace / "Dockerfile.e14-draft").write_text(dockerfile, encoding="utf-8")
    command(["docker", "build", "-f", "Dockerfile.e14-draft", "-t", draft_image, "."],
            cwd=workspace, log=out / "draft-image-build.log")
    (workspace / "Dockerfile.e14-analysis").write_text(
        f"FROM {draft_image}\nUSER root\nRUN apt-get update && apt-get install -y --no-install-recommends "
        "python3 git gcc make libc6-dev strace && rm -rf /var/lib/apt/lists/*\n", encoding="utf-8",
    )
    command(["docker", "build", "-f", "Dockerfile.e14-analysis", "-t", analysis_image, "."],
            cwd=workspace, log=out / "analysis-image-build.log")
    ids = {}
    for kind, image in [("rebuilt_draft", draft_image), ("analysis", analysis_image)]:
        ids[kind] = {"ref": image, "id": command(["docker", "image", "inspect", "--format", "{{.Id}}", image],
                                                cwd=out, log=out / "image-ids.log", timeout=30)}
    save(out / "image-manifest.json", {"dockerfile_sha256": sha(dockerfile.encode()), "images": ids})
    return analysis_image


def local_recheck(cfg, image, patch: str, trace: str, out: Path, checkout: Path):
    api_dir = checkout / "lab/labs/e11e12"
    sys.path.insert(0, str(api_dir))
    spec = importlib.util.spec_from_file_location("e14_a07_api", api_dir / "api.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    folder = out / ("job-" + uuid4().hex)
    folder.mkdir()
    data = detection_input(cfg, image, cfg["repository"]["target_commit"])
    data["idempotency_key"] = trace + "-recheck"
    payload = {"schema_version": "1.0", "trace_id": trace, "job_type": "FULL_CHECK", "input": data}
    save(folder / "request.json", payload)
    (folder / "candidate.patch").write_text(patch, encoding="utf-8")
    store = module.Store(out / "recheck-store", [image], [cfg["repository"]["url"]])
    try:
        checked = store.run_job(folder, {**payload, "job_id": folder.name})
    finally:
        store.pool.shutdown()
    report = json.loads((folder / "evidence/report.json").read_text(encoding="utf-8"))
    if any(f.get("type") == "MISSING" for f in report["findings"]):
        raise E14Error("RECHECK_MISSING_REMAINS")
    if checked.get("patch_sha256") != sha(patch.encode()):
        raise E14Error("RECHECK_PATCH_MISMATCH")
    save(out / "recheck.json", {"execution": "A07 local Docker worker", "job_id": folder.name,
                                "result": checked, "findings": report["findings"]})
    return folder.name


def draft_input(cfg):
    return {"repository": {"url": cfg["repository"]["url"], "commit": cfg["repository"]["target_commit"]},
            "build": {key: cfg["build"][key] for key in ("command", "workdir")},
            "verify": {"command": cfg["verify"]["command"], "expected_output": cfg["verify"]["target_expected_output"]},
            "max_iterations": 3, "time_limit": cfg["timeouts"]["draft"]}


def verify_report(report, source, cfg, job_id):
    if (report.get("repository") != source or report.get("producer_job_id") != job_id
            or report.get("configuration_id") != cfg["configuration_id"]):
        raise E14Error("REPORT_IDENTITY_MISMATCH")
    if not any(f.get("type") == "MISSING" and f.get("target") == "main.o"
               and f.get("dependency") == "policy.h" for f in report.get("findings", [])):
        raise E14Error("EXPECTED_SHIPPING_MISSING_NOT_FOUND")


def run(cfg, out: Path, checkout: Path):
    env = os.environ
    b07_headers = {}
    if env.get("B07_USER") and env.get("B07_PASSWORD"):
        basic = base64.b64encode((env["B07_USER"] + ":" + env["B07_PASSWORD"]).encode()).decode()
        b07_headers["Authorization"] = "Basic " + basic
    a = Client(cfg["a07_url"], {"Authorization": "Bearer " + env["A07_API_TOKEN"]})
    draft = Client(cfg["draft_url"], b07_headers)
    repair = Client(cfg["repair_url"], b07_headers)
    trace = "trace-e14-" + uuid4().hex
    result = {"status": "RUNNING", "trace_id": trace, "stages": [], "rc_accepted": False,
              "scope": "real B07 HTTP services, A07 detection API and independent local A07 Docker worker"}
    save(out / "inputs.json", cfg)
    def job(client, kind, endpoint, data, extra_headers=None):
        data = copy.deepcopy(data)
        data["idempotency_key"] = trace + "-" + kind
        payload = {"schema_version": "1.0", "trace_id": trace, "job_type": kind, "input": data}
        received = client.job(endpoint, payload, out / kind.lower(), cfg["timeouts"]["poll"], headers=extra_headers)
        result["stages"].append({"stage": kind, "job_id": received["job_id"], "status": received["status"]})
        save(out / "result.json", result)
        return received
    try:
        worker_sources = {}
        for name in ("api.py", "worker.py"):
            worker_sources[name] = sha((checkout / "lab/labs/e11e12" / name).read_bytes())
        save(out / "a07-source.json", {"worker_sha256": worker_sources,
             "commit": command(["git", "rev-parse", "HEAD"], cwd=checkout,
                               log=out / "a07-source.log", timeout=15)})
        source = {"url": cfg["repository"]["url"], "commit": cfg["repository"]["target_commit"]}
        llm_headers = {"X-LLM-Api-Url": env["LLM_API_URL"], "X-LLM-Api-Key": env["LLM_API_KEY"], "X-LLM-Model": env["LLM_MODEL"]}
        d = job(draft, "DRAFT", "/v1/dockerfile-jobs", draft_input(cfg), llm_headers)
        dockerfile = d["output"]["dockerfile"]
        (out / "Dockerfile.draft").write_text(dockerfile, encoding="utf-8")
        image = build_analysis(cfg, dockerfile, trace, out)
        f = job(a, "FULL_CHECK", "/v1/full-check-jobs", detection_input(cfg, image, cfg["repository"]["base_commit"]))
        download(a, f["output"]["artifacts"], out / "full_check/artifacts", f["job_id"])
        inc = job(a, "INCREMENTAL_CHECK", "/v1/incremental-check-jobs", incremental_input(cfg, image, f))
        download(a, inc["output"]["artifacts"], out / "incremental_check/artifacts", inc["job_id"])
        comparison = inc["output"].get("comparison") or {}
        if cfg["a07_verify_incremental"] and not all(comparison.get(k) is True for k in ("actual_equal", "declared_equal", "findings_equal")):
            raise E14Error("INCREMENTAL_FULL_COMPARISON_NOT_PASSED")
        metadata = inc["output"]["artifacts"]["report.json"]
        report = json.loads((out / "incremental_check/artifacts/report.json").read_text(encoding="utf-8"))
        verify_report(report, source, cfg, inc["job_id"])
        r = job(repair, "REPAIR", "/v1/repair-jobs", {
            "repository": source, "commit": source["commit"], "md_report_uri": metadata["uri"],
            "md_report_sha256": metadata["sha256"], "makefile": "Makefile",
            "env": {"build": "make clean && make app", "verify": cfg["verify"]["command"],
                    "verify_expected_output": cfg["verify"]["target_expected_output"]},
            "recheck": cfg["recheck"], "time_limit": cfg["timeouts"]["repair"],
        }, llm_headers)
        output = r["output"]
        if not output.get("accepted") or not output.get("git_patch"):
            raise E14Error("REPAIR_NOT_ACCEPTED")
        if not all(output.get("validation", {}).get(k) for k in ("patch_applies", "build", "test", "header_change", "no_missing", "redundant_preserved")):
            raise E14Error("REPAIR_VALIDATION_NOT_PASSED")
        patch = output["git_patch"]
        (out / "repair/candidate.patch").write_text(patch, encoding="utf-8")
        jid = local_recheck(cfg, image, patch, trace, out, checkout)
        result["stages"].append({"stage": "RECHECK", "job_id": jid, "execution": "A07 local Docker worker"})
        result.update(status="SUCCEEDED", patch_sha256=sha(patch.encode()),
                      remaining_acceptance=["isolated deployment and source/image identity", "timeout, bad patch and service-unavailable recovery", "full DRAFT server logs and release manifest"])
    except Exception as exc:
        # Keep untrusted upstream exception messages out of console and evidence.
        result.update(status="FAILED", error={"code": str(exc) if isinstance(exc, E14Error) else type(exc).__name__})
    save(out / "result.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--a07-checkout", type=Path)
    parser.add_argument("--confirm-a07-docker-host", action="store_true",
                        help="operator confirms this host shares the Docker daemon used by the A07 API")
    parser.add_argument("--run", action="store_true", help="run on the A07 Linux Docker host after successful preflight")
    args = parser.parse_args(argv)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = (args.out or ROOT / "work/e14" / (stamp + "-" + uuid4().hex[:6])).resolve()
    out.mkdir(parents=True, exist_ok=False)
    try:
        cfg = load_config(args.config)
        check = preflight(cfg, checkout=args.a07_checkout, same_docker_host=args.confirm_a07_docker_host)
        save(out / "preflight.json", check)
        save(out / "public-inputs.json", cfg)
        if not args.run or check["status"] != "READY":
            print(json.dumps({"status": check["status"], "missing": check["missing"], "evidence_dir": str(out)}, ensure_ascii=False))
            return 0 if check["status"] == "READY" else 2
        result = run(cfg, out, args.a07_checkout.resolve())
        print(json.dumps({"status": result["status"], "stages_completed": len(result["stages"]), "rc_accepted": False, "evidence_dir": str(out)}, ensure_ascii=False))
        return 0 if result["status"] == "SUCCEEDED" else 1
    except (E14Error, OSError, ValueError) as exc:
        code = str(exc) if isinstance(exc, E14Error) else type(exc).__name__
        save(out / "result.json", {"status": "BLOCKED", "error": {"code": code}, "rc_accepted": False})
        print(json.dumps({"status": "BLOCKED", "code": code, "evidence_dir": str(out)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
