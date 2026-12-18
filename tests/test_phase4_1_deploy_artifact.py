"""Phase 4.1 regression tests: the interrupted production frontend.

Fail against deployed revision 20d059f, where scripts/30_build_release_artifact.py
unconditionally injected <meta name="pawdividend-static-preview"> into dist/index.html,
which made app.js skip bootWorkspace() on the public site.
"""

from __future__ import annotations

import importlib.util

import pytest

from pawdividend.config import PROJECT_ROOT, index_has_static_preview_marker


def _load_script(name: str):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), PROJECT_ROOT / "scripts" / name)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_default_build_is_not_a_static_preview(tmp_path):
    build30 = _load_script("30_build_release_artifact.py")
    build30.build_dist(tmp_path / "dist")
    html = (tmp_path / "dist" / "index.html").read_text(encoding="utf-8")
    assert not index_has_static_preview_marker(html), "production default build must not carry the static-preview marker"
    assert 'name="pawdividend-static-preview"' not in html


def test_static_preview_requires_explicit_request(tmp_path):
    build30 = _load_script("30_build_release_artifact.py")
    build30.build_dist(tmp_path / "preview", static_preview=True)
    html = (tmp_path / "preview" / "index.html").read_text(encoding="utf-8")
    assert index_has_static_preview_marker(html)


def test_staging_guard_rejects_preview_dist(tmp_path):
    stage41 = _load_script("41_stage_cloudflare_worker.py")
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text('<!doctype html><meta name="pawdividend-static-preview" content="true">', encoding="utf-8")
    with pytest.raises(SystemExit) as excinfo:
        stage41.assert_production_dist(root=tmp_path)
    assert "static-preview" in str(excinfo.value)
    (dist / "index.html").write_text("<!doctype html><title>PawDividend</title>", encoding="utf-8")
    stage41.assert_production_dist(root=tmp_path)


def test_missing_dist_is_rejected(tmp_path):
    stage41 = _load_script("41_stage_cloudflare_worker.py")
    with pytest.raises(SystemExit):
        stage41.assert_production_dist(root=tmp_path)


def test_verifier_and_worker_carry_the_guard():
    verifier = (PROJECT_ROOT / "scripts" / "31_verify_release_candidate.py").read_text(encoding="utf-8")
    assert "index_has_static_preview_marker" in verifier
    worker = (PROJECT_ROOT / "deploy" / "cloudflare" / "worker.py").read_text(encoding="utf-8")
    assert "/sw.js" in worker and "no-store, max-age=0" in worker and "cdn-cache-control" in worker
    sw = (PROJECT_ROOT / "src" / "pawdividend" / "static" / "sw.js").read_text(encoding="utf-8")
    assert "pawdividend-sandbox-v3" in sw
    assert "skipWaiting" in sw and "clients.claim" in sw
    assert 'cache: "no-store"' in sw
    app = (PROJECT_ROOT / "src" / "pawdividend" / "static" / "app.js").read_text(encoding="utf-8")
    assert 'updateViaCache: "none"' in app
    assert "controllerchange" in app
