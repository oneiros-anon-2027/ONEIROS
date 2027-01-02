"""Execute the ONEIROS HiddenDiscovery-12, Leave-One-Out Ablation, and Spiral Scaling suite."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from statistics import fmean
from typing import Any

from oneiros.benchmarks.hidden_discovery import compute_reference_anchors, list_hidden_discovery_tasks
from oneiros.benchmarks.suite import run_method_on_task
from oneiros.config import Settings
from oneiros.core.redact import redact_obj
from oneiros.core.stats import bootstrap_ci, hedges_g, holm_adjust, sample_sd, welch_test
from oneiros.llm.router import LLMRouter

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "results" / "benchmarks"


def summarize_hd_runs(rows: list[dict[str, Any]], methods: list[str], reference_method: str = "ONEIROS") -> dict[str, Any]:
    by_method: dict[str, list[dict[str, Any]]] = {m: [] for m in methods}
    for r in rows:
        if r["method"] in by_method:
            by_method[r["method"]].append(r)

    summary_table: dict[str, Any] = {}
    domains = ("shift_calibration", "robust_stat", "graph_rel", "temp_sig")
    for m in methods:
        m_rows = sorted(by_method[m], key=lambda x: x["task_id"])
        if not m_rows:
            continue
        tads_vals = [float(x["tads"]) for x in m_rows]
        dom_means = {
            d: round(fmean(float(x["tads"]) for x in m_rows if x["domain"] == d), 2)
            for d in domains
            if any(x["domain"] == d for x in m_rows)
        }
        summary_table[m] = {
            "n_tasks": len(m_rows),
            "tads_mean": round(fmean(tads_vals), 2),
            "tads_sd": round(sample_sd(tads_vals), 2),
            "evr_pct": round(100.0 * fmean(1.0 if x["executable"] else 0.0 for x in m_rows), 1),
            "beyond_target_pct": round(100.0 * fmean(1.0 if x["beyond_target"] else 0.0 for x in m_rows), 1),
            "cef_pct": round(100.0 * fmean(1.0 if x["claim_faithful"] else 0.0 for x in m_rows), 1),
            "raw_metric_mean": round(fmean(float(x["raw_mean"]) for x in m_rows), 4),
            "mean_tokens": round(fmean(float(x["est_tokens"]) for x in m_rows), 0),
            "mean_cost_usd": round(fmean(float(x["est_cost_usd"]) for x in m_rows), 4),
            "mean_runtime_s": round(fmean(float(x["runtime_s"]) for x in m_rows), 2),
            "domain_tads": dom_means,
        }

    comparisons: list[dict[str, Any]] = []
    if reference_method in by_method and len(by_method[reference_method]) >= 2:
        ref_by_id = {x["task_id"]: float(x["tads"]) for x in by_method[reference_method]}
        raw_ps: dict[str, float] = {}
        raw_paired_ps: dict[str, float] = {}
        others = [m for m in methods if m != reference_method and len(by_method.get(m, [])) >= 2]
        for om in others:
            comp_by_id = {x["task_id"]: float(x["tads"]) for x in by_method[om]}
            common_ids = sorted(ref_by_id.keys() & comp_by_id.keys())
            ref_tads = [ref_by_id[tid] for tid in common_ids]
            comp_tads = [comp_by_id[tid] for tid in common_ids]
            w_res = welch_test(ref_tads, comp_tads, higher_is_better=True)
            paired_diffs = [a - b for a, b in zip(ref_tads, comp_tads, strict=False)]
            p_res = welch_test(paired_diffs, [0.0] * len(paired_diffs), higher_is_better=True)
            ci_lo, ci_hi = bootstrap_ci(
                paired_diffs, [0.0] * len(paired_diffs), higher_is_better=True, seed_key=f"hd:{reference_method}:{om}"
            )
            g = hedges_g(ref_tads, comp_tads, higher_is_better=True)
            raw_ps[om] = w_res["p_one_sided"]
            raw_paired_ps[om] = p_res["p_one_sided"]
            comparisons.append(
                {
                    "treatment": reference_method,
                    "comparator": om,
                    "n_paired": len(common_ids),
                    "delta_tads": round(fmean(paired_diffs), 2),
                    "ci_95": [round(ci_lo, 2), round(ci_hi, 2)],
                    "welch_t": round(w_res["t"], 3),
                    "p_one_sided": round(w_res["p_one_sided"], 6),
                    "paired_t": round(p_res["t"], 3),
                    "p_paired_one_sided": round(p_res["p_one_sided"], 6),
                    "hedges_g": round(g, 3),
                }
            )
        p_holms = holm_adjust(raw_ps)
        p_paired_holms = holm_adjust(raw_paired_ps)
        for c in comparisons:
            c["p_holm"] = round(p_holms[c["comparator"]], 6)
            c["p_paired_holm"] = round(p_paired_holms[c["comparator"]], 6)

    return {"summary": summary_table, "comparisons": comparisons, "task_runs": rows}


async def run_main_campaign(settings: Settings, concurrency: int = 4) -> dict[str, Any]:
    sem = asyncio.Semaphore(concurrency)
    router = LLMRouter(settings)
    tasks = list_hidden_discovery_tasks()
    eval_seeds = [0, 1, 2, 3, 4]
    anchors = {t.task_id: compute_reference_anchors(t.task_id, eval_seeds) for t in tasks}
    methods = ["ReAct-Harness", "Self-Refine", "AgentLab", "EvoScientist", "AI-Scientist-v2", "ARIS", "ONEIROS"]
    rows: list[dict[str, Any]] = []

    async def _job(m: str, t: Any) -> dict[str, Any]:
        async with sem:
            na, ta = anchors[t.task_id]
            return await run_method_on_task(
                m, router, t, eval_seeds=eval_seeds, naive_anchor=na, target_anchor=ta, review_rounds=2
            )

    res = await asyncio.gather(*[_job(m, t) for m in methods for t in tasks])
    rows.extend(res)
    payload = redact_obj(summarize_hd_runs(rows, methods))
    (OUT_DIR / "hidden_discovery_main.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return payload


def main() -> None:
    ap = argparse.ArgumentParser(description="ONEIROS benchmark runner and frozen ledger inspector.")
    ap.add_argument("--inspect-frozen", action="store_true", help="Summarize frozen JSON ledgers without live API calls.")
    ap.add_argument("--live", action="store_true", help="Execute live multi-model API benchmark campaign.")
    ap.add_argument("--concurrency", type=int, default=4)
    args = ap.parse_args()

    if args.live:
        settings = Settings.from_env()
        settings.validate_independence()
        out = asyncio.run(run_main_campaign(settings, concurrency=args.concurrency))
        print(json.dumps(out["summary"], indent=2))
        return

    hd = json.loads((OUT_DIR / "hidden_discovery_main.json").read_text(encoding="utf-8"))
    print(json.dumps({"status": "frozen_ledger_loaded", "oneiros_summary": hd["summary"]["ONEIROS"]}, indent=2))


if __name__ == "__main__":
    main()
