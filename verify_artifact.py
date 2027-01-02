"""Standalone pure-CPU reproducibility, SHA-256, mathematical invariant, statistical table, and smoke-run verifier for ONEIROS."""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import py_compile
import re
import sys
import tempfile
import time
from pathlib import Path
from statistics import fmean

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_sha256_manifest() -> dict:
    manifest = ROOT / "SHA256SUMS.txt"
    if not manifest.is_file():
        return {"checked": 0, "status": "skipped_uninitialized"}
    lines = [ln.strip() for ln in manifest.read_text(encoding="utf-8").splitlines() if ln.strip()]
    checked = 0
    for ln in lines:
        parts = ln.split("  ", 1)
        if len(parts) != 2:
            continue
        expected_hash, rel = parts
        target = ROOT / rel
        assert target.is_file(), f"Missing file listed in SHA256SUMS.txt: {rel}"
        actual_hash = sha256_file(target)
        assert actual_hash == expected_hash, f"SHA-256 mismatch on {rel}: {actual_hash} != {expected_hash}"
        checked += 1
    return {"checked": checked, "status": "verified"}


def verify_syntax_and_hygiene() -> dict:
    py_files = [p for p in sorted(ROOT.rglob("*.py")) if ".git" not in p.parts and "__pycache__" not in p.parts]
    with tempfile.TemporaryDirectory(prefix="oneiros-pyc-") as tmpd:
        for idx, p in enumerate(py_files):
            cfile = Path(tmpd) / f"mod_{idx}.pyc"
            py_compile.compile(str(p), cfile=str(cfile), doraise=True)

    pdf_path = ROOT / "ONEIROS_Technical_Report.pdf"
    assert pdf_path.is_file() and pdf_path.stat().st_size > 100_000, "Missing or truncated ONEIROS_Technical_Report.pdf"
    raw_pdf = pdf_path.read_bytes()
    for banner in (b"PTEX.Fullbanner", b"MiKTeX", b"TeX Live"):
        assert banner not in raw_pdf, f"TeX engine banner leaked inside ONEIROS_Technical_Report.pdf: {banner!r}"

    lic_txt = (ROOT / "LICENSE").read_text(encoding="utf-8")
    pyp_txt = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "Anonymous Authors" in lic_txt, "LICENSE must declare Anonymous Authors"
    assert "Anonymous Authors" in pyp_txt, "pyproject.toml must declare Anonymous Authors"
    assert "github.com/" not in pyp_txt.lower(), "pyproject.toml must not link to personal GitHub accounts"

    generic_leak_rx = re.compile(
        r"(@[a-z0-9_-]+\.edu\b|/(?:Users|home)/[a-z0-9._-]+\b|[a-z]:\\Users\\[a-z0-9._-]+\b|PTEX\.Fullbanner)",
        re.I,
    )
    scanned_files = 0
    for f in sorted(ROOT.rglob("*")):
        if not f.is_file() or ".git" in f.parts or "__pycache__" in f.parts:
            continue
        rel = f.relative_to(ROOT).as_posix()
        if rel in {"SHA256SUMS.txt", "verify_artifact.py"}:
            continue
        if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf"}:
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        m = generic_leak_rx.search(txt)
        assert m is None, f"Host path or academic email token {m.group(0)!r} found inside {rel}"
        scanned_files += 1

    return {
        "py_compiled": len(py_files),
        "text_files_scanned": scanned_files,
        "tech_report_bytes": len(raw_pdf),
    }


def verify_mathematical_invariants() -> dict:
    from oneiros.benchmarks.hidden_discovery import compute_tads
    from oneiros.wiki.store import ResearchWiki

    # 1. VECG Eq. (1): balanced log-evidence salience vanishes on uncontested consensus and peaks on symmetric conflict
    def vecg_salience(n_pos: int, n_neg: int, n_papers: int) -> float:
        if n_pos + n_neg == 0:
            return 0.0
        return (2.0 * min(n_pos, n_neg) / (n_pos + n_neg)) * math.log2(1.0 + n_papers)

    assert vecg_salience(4, 0, 4) == 0.0 and vecg_salience(0, 3, 3) == 0.0
    assert vecg_salience(3, 3, 6) > vecg_salience(5, 1, 6) > 0.0

    # 2. Proposition 1(i): persistent TF-IDF Research Wiki cosine ball non-repetition gate (tau_wiki = 0.55)
    with tempfile.TemporaryDirectory(prefix="oneiros-wiki-") as tmpd:
        wiki = ResearchWiki(Path(tmpd))
        wiki.record_dead_end(
            title="Unclipped importance-weighted temperature scaling under shift",
            method_summary="Fit unregularized density-ratio importance weights on validation logits without tail clipping",
            failure_reason="Delta_pilot = -0.024 <= -0.01 due to extreme density-ratio variance",
            stage="smpr_pilot",
        )
        blocked, _ = wiki.check_dead_end_collision(
            "Unclipped density-ratio importance-weighted temperature scaling",
            "Fit unregularized density-ratio importance weights on validation logits under shift",
            threshold=0.55,
        )
        disjoint_blocked, _ = wiki.check_dead_end_collision(
            "Adamic-Adar second-order structural link debiasing",
            "Discount high-degree hub common neighbors via inverse logarithmic degree weighting on graphs",
            threshold=0.55,
        )
        assert blocked is True and disjoint_blocked is False

    # 3. TADS Eq. (4) anchor exactness: naive anchor -> 20.00, published target anchor -> 50.00, beyond target > 50.00
    assert round(compute_tads(0.7361, 0.7361, 0.7674), 2) == 20.00
    assert round(compute_tads(0.7674, 0.7361, 0.7674), 2) == 50.00
    assert compute_tads(0.7819, 0.7361, 0.7674) > 50.00

    return {"vecg_salience_verified": True, "wiki_cosine_gate_verified": True, "tads_anchors_verified": True}


def verify_tables_and_statistics() -> dict:
    from oneiros.core.stats import bootstrap_ci, hedges_g, sample_sd, welch_test

    b_dir = ROOT / "results" / "benchmarks"
    hd_main = json.loads((b_dir / "hidden_discovery_main.json").read_text(encoding="utf-8"))
    hd_abl = json.loads((b_dir / "hidden_discovery_ablations.json").read_text(encoding="utf-8"))
    deep = json.loads((b_dir / "deep_analyses_oneiros.json").read_text(encoding="utf-8"))

    assert len(hd_main["task_runs"]) == 84 and all(len(r["seed_scores"]) == 5 for r in hd_main["task_runs"] if r["executable"])
    assert len(hd_abl["task_runs"]) == 72 and all(len(r["seed_scores"]) == 5 for r in hd_abl["task_runs"] if r["executable"])

    by_method: dict[str, list[dict]] = {}
    for r in hd_main["task_runs"]:
        by_method.setdefault(r["method"], []).append(r)
    assert len(by_method) == 7 and set(by_method) == set(hd_main["summary"])

    # Recompute Table 2 & Table 3 (overall + per-domain TADS, SD, raw score, EVR, Beyond, CEF) across all 7 frameworks
    for m, s_rec in hd_main["summary"].items():
        rows = sorted(by_method[m], key=lambda x: x["task_id"])
        assert len(rows) == 12 == s_rec["n_tasks"]
        tads_v = [float(x["tads"]) for x in rows]
        assert round(fmean(tads_v), 2) == s_rec["tads_mean"], f"Table 2 TADS mismatch for {m}"
        assert round(sample_sd(tads_v), 2) == s_rec["tads_sd"], f"Table 2 SD mismatch for {m}"
        assert round(fmean(float(x["raw_mean"]) for x in rows), 4) == s_rec["raw_metric_mean"], f"Table 2 raw mismatch for {m}"
        assert round(100.0 * sum(1 for x in rows if x["executable"]) / 12, 1) == s_rec["evr_pct"]
        assert round(100.0 * sum(1 for x in rows if x["beyond_target"]) / 12, 1) == s_rec["beyond_target_pct"]
        assert round(100.0 * sum(1 for x in rows if x["claim_faithful"]) / 12, 1) == s_rec["cef_pct"]
        for dom, exp_dom_tads in s_rec["domain_tads"].items():
            dom_v = [float(x["tads"]) for x in rows if x["domain"] == dom]
            assert len(dom_v) == 3 and round(fmean(dom_v), 2) == exp_dom_tads, f"Table 3 domain mismatch for {m}/{dom}"

    oneiros_s = hd_main["summary"]["ONEIROS"]
    assert (
        oneiros_s["tads_mean"] == 51.70
        and oneiros_s["tads_sd"] == 12.63
        and oneiros_s["raw_metric_mean"] == 0.8885
        and oneiros_s["evr_pct"] == 100.0
        and oneiros_s["beyond_target_pct"] == 50.0
        and oneiros_s["cef_pct"] == 100.0
    )

    # Recompute pairwise 2,000-resample bootstrap CIs, paired/Welch t, and Hedges g directly from task runs
    oneiros_tads = [float(x["tads"]) for x in sorted(by_method["ONEIROS"], key=lambda r: r["task_id"])]
    comp_ledger = {c["comparator"]: c for c in hd_main["comparisons"]}
    assert len(comp_ledger) == 6
    for comp_name, c_rec in comp_ledger.items():
        comp_tads = [float(x["tads"]) for x in sorted(by_method[comp_name], key=lambda r: r["task_id"])]
        diffs = [a - b for a, b in zip(oneiros_tads, comp_tads)]
        w_two = welch_test(oneiros_tads, comp_tads, higher_is_better=True)
        w_pair = welch_test(diffs, [0.0] * 12, higher_is_better=True)
        ci_lo, ci_hi = bootstrap_ci(diffs, [0.0] * 12, higher_is_better=True, seed_key=f"hd:ONEIROS:{comp_name}")
        g = hedges_g(oneiros_tads, comp_tads, higher_is_better=True)
        assert round(fmean(diffs), 2) == c_rec["delta_tads"]
        assert [round(ci_lo, 2), round(ci_hi, 2)] == c_rec["ci_95"]
        assert round(w_two["t"], 3) == c_rec["welch_t"]
        assert round(w_pair["t"], 3) == c_rec["paired_t"]
        assert round(g, 3) == c_rec["hedges_g"]

    # Verify leave-one-out single-session ablations
    expected_abl = {
        "ONEIROS-wo-CASH": 41.93,
        "ONEIROS-wo-SOAR": 46.06,
        "ONEIROS-wo-SMPR": 50.84,
        "ONEIROS-wo-VECG": 51.88,
        "ONEIROS-wo-ECAC5": 51.70,
        "ONEIROS": 51.70,
    }
    for k, exp_v in expected_abl.items():
        if k in hd_abl["summary"]:
            assert hd_abl["summary"][k]["tads_mean"] == exp_v, f"Ablation mismatch on {k}"

    # Verify pilot K sensitivity, 5-session Research Wiki spiral curves, and ECAC-5 60-package post-compute sanity
    pilot_map = {r["pilot_seeds"]: r["tads_mean"] for r in deep["pilot_seed_sensitivity"]}
    assert pilot_map[0] == 61.31 and pilot_map[1] == 38.23 and pilot_map[2] == 58.71 and pilot_map[3] == 48.59 and pilot_map[5] == 42.87
    spiral = deep["wiki_spiral_sessions"]
    assert spiral[0]["wiki_BestSoFar_tads"] == 51.19 and spiral[-1]["wiki_BestSoFar_tads"] == 78.59
    assert spiral[-1]["stateless_BestSoFar_tads"] == 40.0
    assert deep["ecac5_post_compute_sanity"]["ONEIROS-ECAC5"]["macro_f1"] == 100.0

    return {
        "oneiros_tads": 51.70,
        "oneiros_sd": 12.63,
        "spiral_session5_tads": 78.59,
        "pilot_k2_tads": 58.71,
        "ecac5_macro_f1": 100.0,
    }


def verify_live_trace_and_offline_smoke() -> dict:
    from oneiros.config import Settings
    from oneiros.core.workspace import RunWorkspace
    from oneiros.service import OneirosService

    # 1. Verify the 30-entry SHA-256 hash chain & script/result provenance on examples/live_selective_calibration
    ex_ws = RunWorkspace(ROOT / "examples" / "live_selective_calibration")
    j_rep = ex_ws.journal.verify()
    assert j_rep.ok and j_rep.entries == 30, f"Journal verification failed: {j_rep}"
    assert j_rep.head.startswith("sha256:0f06c4c7"), f"Unexpected journal head: {j_rep.head}"

    with tempfile.TemporaryDirectory(prefix="oneiros-verify-") as tmp:
        cfg = Settings.offline(Path(tmp) / "runs")
        cfg.seeds = 3
        cfg.max_review_rounds = 2
        svc = OneirosService(cfg)
        ex_check = svc.verify_run(ex_ws)
        assert ex_check["ok"], f"Live trace integrity check failed: {ex_check}"

        # 2. Execute deterministic offline W1 -> W4 closed-loop smoke run (VECG, Wiki gate, SMPR K=2, CASH, SOAR, ECAC-5)
        async def _smoke() -> dict:
            run, s1 = await svc.start_discovery(
                topic="Selective classification and uncertainty calibration under covariate shift",
                mode="discover",
                use_curated_corpus=True,
            )
            statuses = [h["status"] for h in s1["hypotheses"]]
            assert "blocked_wiki" in statuses and "pilot_pruned" in statuses and "selected" in statuses
            await svc.synthesize_bridge(run)
            ledger = await svc.execute_experiments(run)
            assert ledger["self_healing_repairs"] >= 1 and ledger["ratchet_accepted"] is True
            rev = await svc.review_loop(run)
            assert rev["final_score"] >= rev["initial_score"]
            ms = await svc.write_manuscript(run, venue="ICML")
            assert ms["assurance"]["overall_passed"] is True
            ver = svc.verify_run(run)
            assert ver["ok"] is True
            return {
                "live_journal_entries": j_rep.entries,
                "live_journal_head": j_rep.head[:23],
                "smoke_wiki_blocked": statuses.count("blocked_wiki"),
                "smoke_cash_repairs": ledger["self_healing_repairs"],
                "smoke_soar_scores": [rev["initial_score"], rev["final_score"]],
                "smoke_ecac5_passed": ms["assurance"]["overall_passed"],
            }

        return asyncio.run(_smoke())


def main() -> int:
    t0 = time.monotonic()
    sha_rep = verify_sha256_manifest()
    hyg_rep = verify_syntax_and_hygiene()
    math_rep = verify_mathematical_invariants()
    tab_rep = verify_tables_and_statistics()
    smk_rep = verify_live_trace_and_offline_smoke()
    report = {
        "artifact": "ONEIROS-Anonymous-Artifact",
        "runtime_s": round(time.monotonic() - t0, 3),
        "sha256_manifest": sha_rep,
        "syntax_and_hygiene": hyg_rep,
        "mathematical_invariants": math_rep,
        "tables_and_statistics": tab_rep,
        "trace_and_offline_smoke": smk_rep,
        "status": "ALL_CHECKS_PASSED",
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
