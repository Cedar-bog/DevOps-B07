"""Offline contract and evidence checks; never starts services or Docker."""

import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("e14_controller", HERE / "run_e14.py")
e14 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e14)


@pytest.fixture
def cfg():
    return e14.load_config(e14.DEFAULT_CONFIG, environ={})


def test_draft_request_passes_actual_service_validator(cfg, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "services/draft"))
    from draft.service_runner import validate_request
    data = e14.draft_input(cfg)
    data["idempotency_key"] = "e14-contract-test"
    normalized = validate_request({"schema_version": "1.0", "trace_id": "trace-e14-test",
                                   "job_type": "DRAFT", "input": data})
    assert normalized["build"] == {"command": "make app", "workdir": "/app"}
    assert normalized["verify"]["expected_output"] == "19"


def test_incremental_uses_current_full_job_cache_and_requests_comparison(cfg):
    cache = {"uri": "artifact://pair07/job-" + "a" * 32 + "/cache.json", "sha256": "b" * 64}
    full = {"output": {"artifacts": {"cache.json": cache}}}
    result = e14.incremental_input(cfg, "test-analysis:run", full)
    assert result["baseline"]["actual_graph_uri"] == cache["uri"]
    assert result["baseline"]["sha256"] == cache["sha256"]
    assert result["base_commit"] == cfg["repository"]["base_commit"]
    assert result["verify"] is True
    assert 'test "$actual" = 19' in result["build"]["verify_command"]
    baseline = e14.detection_input(cfg, "test-analysis:run", cfg["repository"]["base_commit"])
    assert 'test "$actual" = 12' in baseline["build"]["verify_command"]


@pytest.mark.parametrize("url", ["https://user:pass@example.org", "https://example.org/read/private",
                                     "https://example.org?key=private", "http://example.org"])
def test_private_or_unprotected_urls_are_rejected_without_echo(url):
    with pytest.raises(e14.E14Error) as caught:
        e14.public_url(url)
    assert url not in str(caught.value)


def test_config_disallows_extra_credential_fields(cfg, tmp_path):
    cfg["api_token"] = "test-only-marker"
    path = tmp_path / "public-config.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(e14.E14Error, match="credential fields are not allowed"):
        e14.load_config(path, environ={})


def test_preflight_reports_presence_without_values_and_requires_host_confirmation(cfg, monkeypatch, tmp_path):
    monkeypatch.setattr(e14.sys, "platform", "linux")
    monkeypatch.setattr(e14.shutil, "which", lambda _: "/usr/bin/docker")
    api = tmp_path / "lab/labs/e11e12/api.py"
    api.parent.mkdir(parents=True)
    api.touch()
    cfg.update(draft_url="http://127.0.0.1:8080", repair_url="http://127.0.0.1:8081")
    env = {k: "test-only-marker" for k in e14.AUTH_NAMES}
    check = e14.preflight(cfg, environ=env, checkout=tmp_path)
    assert check["status"] == "BLOCKED"
    assert check["missing"] == ["a07_same_docker_host_confirmed"]
    assert "test-only-marker" not in json.dumps(check)
    assert e14.preflight(cfg, environ=env, checkout=tmp_path, same_docker_host=True)["status"] == "READY"


def test_https_gateway_requires_basic_pair_but_loopback_does_not(cfg):
    cfg.update(draft_url="https://example.org/draft", repair_url="https://example.org/mdfixer")
    env = {name: "test-only-marker" for name in e14.AUTH_NAMES}
    check = e14.preflight(cfg, environ=env)
    assert "B07_USER" in check["missing"] and "B07_PASSWORD" in check["missing"]
    cfg.update(draft_url="http://127.0.0.1:28080", repair_url="http://127.0.0.1:28081")
    check = e14.preflight(cfg, environ=env)
    assert "B07_USER" not in check["missing"] and "B07_PASSWORD" not in check["missing"]


def artifact_fixture():
    jid = "job-" + "a" * 32
    raw = b'{"current":"run"}'
    metadata = {name: {"uri": f"artifact://pair07/{jid}/{name}", "sha256": e14.sha(raw), "bytes": len(raw)}
                for name in ("cache.json", "report.json", "evidence.tar.gz")}
    return jid, raw, metadata


@pytest.mark.parametrize("mutation,code", [("hash", "ARTIFACT_HASH_MISMATCH"),
    ("header", "ARTIFACT_HASH_MISMATCH"), ("size", "ARTIFACT_SIZE_MISMATCH"),
    ("identity", "UNEXPECTED_ARTIFACT_URI"), ("missing", "UNEXPECTED_ARTIFACT_SET")])
def test_download_rejects_corruption_or_old_job(tmp_path, mutation, code):
    jid, raw, metadata = artifact_fixture()
    headers = {"x-artifact-sha256": e14.sha(raw)}
    if mutation == "hash":
        metadata["cache.json"]["sha256"] = "0" * 64
    elif mutation == "header":
        headers.clear()
    elif mutation == "size":
        metadata["cache.json"]["bytes"] += 1
    elif mutation == "identity":
        metadata["cache.json"]["uri"] = metadata["cache.json"]["uri"].replace(jid, "job-" + "b" * 32)
    else:
        del metadata["cache.json"]
    class FakeClient:
        def call(self, _):
            return raw, headers
    with pytest.raises(e14.E14Error, match=code):
        e14.download(FakeClient(), metadata, tmp_path, jid)
    assert not (tmp_path / "verified-manifest.json").exists()


def test_download_saves_verified_manifest(tmp_path):
    jid, raw, metadata = artifact_fixture()
    class FakeClient:
        def call(self, path):
            assert path.startswith(f"/v1/artifacts/pair07/{jid}/")
            return raw, {"x-artifact-sha256": e14.sha(raw)}
    e14.download(FakeClient(), metadata, tmp_path, jid)
    manifest = json.loads((tmp_path / "verified-manifest.json").read_text())
    assert len(manifest) == 3
    assert all(item["sha256"] == e14.sha(raw) for item in manifest)


def test_report_requires_current_source_configuration_and_missing_finding(cfg):
    source = {"url": cfg["repository"]["url"], "commit": cfg["repository"]["target_commit"]}
    report = {"repository": source, "producer_job_id": "current-job", "configuration_id": cfg["configuration_id"],
              "findings": [{"type": "MISSING", "target": "main.o", "dependency": "policy.h"}]}
    e14.verify_report(report, source, cfg, "current-job")
    with pytest.raises(e14.E14Error, match="REPORT_IDENTITY_MISMATCH"):
        e14.verify_report(report, source, cfg, "old-job")
    report["findings"] = []
    with pytest.raises(e14.E14Error, match="EXPECTED_SHIPPING_MISSING_NOT_FOUND"):
        e14.verify_report(report, source, cfg, "current-job")


def test_blocked_run_never_calls_pipeline(cfg, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(e14, "load_config", lambda _: cfg)
    monkeypatch.setattr(e14, "preflight", lambda *a, **k: {"status": "BLOCKED", "missing": ["B07_USER"]})
    def forbidden(*a):
        pytest.fail("blocked preflight must not call services or Docker")
    monkeypatch.setattr(e14, "run", forbidden)
    out = tmp_path / "evidence"
    assert e14.main(["--out", str(out), "--run"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "BLOCKED"
    assert not (out / "result.json").exists()


@pytest.mark.parametrize("comparison_ok", [True, False])
def test_pipeline_binds_live_stage_outputs_and_never_claims_release_acceptance(cfg, monkeypatch, tmp_path, comparison_ok):
    """Simulated transport only; this is not E14 execution evidence."""
    cfg.update(draft_url="http://127.0.0.1:8080", repair_url="http://127.0.0.1:8081")
    for name in e14.AUTH_NAMES:
        monkeypatch.setenv(name, "test-only-auth-marker")
    checkout = tmp_path / "a07"
    api = checkout / "lab/labs/e11e12"
    api.mkdir(parents=True)
    (api / "api.py").write_text("# offline stand-in", encoding="utf-8")
    (api / "worker.py").write_text("# offline stand-in", encoding="utf-8")
    out = tmp_path / "run"
    out.mkdir()
    calls = []
    ids = {kind: "job-" + letter * 32 for kind, letter in
           [("DRAFT", "a"), ("FULL_CHECK", "b"), ("INCREMENTAL_CHECK", "c"), ("REPAIR", "d")]}
    def metadata(kind):
        return {name: {"uri": f"artifact://pair07/{ids[kind]}/{name}", "sha256": "e" * 64, "bytes": 0}
                for name in ("cache.json", "report.json", "evidence.tar.gz")}
    class FakeClient:
        def __init__(self, *_):
            pass
        def job(self, endpoint, payload, folder, timeout, headers=None):
            kind = payload["job_type"]
            calls.append(kind)
            folder.mkdir()
            if kind == "DRAFT":
                output = {"dockerfile": "FROM gcc:13-bookworm\n"}
                assert headers["X-LLM-Api-Key"] == "test-only-auth-marker"
            elif kind == "FULL_CHECK":
                output = {"artifacts": metadata(kind)}
            elif kind == "INCREMENTAL_CHECK":
                assert payload["input"]["baseline"]["actual_graph_uri"] == metadata("FULL_CHECK")["cache.json"]["uri"]
                output = {"artifacts": metadata(kind), "comparison": {key: comparison_ok for key in
                          ("actual_equal", "declared_equal", "findings_equal")}}
            else:
                assert payload["input"]["md_report_uri"] == metadata("INCREMENTAL_CHECK")["report.json"]["uri"]
                assert payload["input"]["md_report_sha256"] == "e" * 64
                output = {"accepted": True, "git_patch": "test-only-patch\n", "validation": {key: True for key in
                          ("patch_applies", "build", "test", "header_change", "no_missing", "redundant_preserved")}}
            return {**payload, "status": "SUCCEEDED", "job_id": ids[kind], "output": output}
    def fake_download(client, data, folder, jid):
        folder.mkdir(parents=True)
        if jid == ids["INCREMENTAL_CHECK"]:
            e14.save(folder / "report.json", {"repository": e14.draft_input(cfg)["repository"],
                "configuration_id": cfg["configuration_id"], "producer_job_id": jid,
                "findings": [{"type": "MISSING", "target": "main.o", "dependency": "policy.h"}]})
    monkeypatch.setattr(e14, "Client", FakeClient)
    monkeypatch.setattr(e14, "download", fake_download)
    monkeypatch.setattr(e14, "command", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(e14, "build_analysis", lambda *a: "test-analysis:run")
    def fake_recheck(cfg, image, patch, trace, out, checkout):
        assert patch == "test-only-patch\n"
        calls.append("RECHECK")
        return "test-only-recheck"
    monkeypatch.setattr(e14, "local_recheck", fake_recheck)
    result = e14.run(cfg, out, checkout)
    assert result["rc_accepted"] is False
    if comparison_ok:
        assert result["status"] == "SUCCEEDED"
        assert calls == ["DRAFT", "FULL_CHECK", "INCREMENTAL_CHECK", "REPAIR", "RECHECK"]
        assert result["remaining_acceptance"]
    else:
        assert result["status"] == "FAILED"
        assert calls == ["DRAFT", "FULL_CHECK", "INCREMENTAL_CHECK"]
        assert result["error"]["code"] == "INCREMENTAL_FULL_COMPARISON_NOT_PASSED"
    for path in out.rglob("*.json"):
        assert "test-only-auth-marker" not in path.read_text(encoding="utf-8")
