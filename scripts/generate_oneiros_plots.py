"""Generate ONEIROS publication figures directly from results/benchmarks/*.json."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BENCH_DIR = ROOT / "results" / "benchmarks"


def _load(name: str) -> dict[str, Any]:
    return json.loads((BENCH_DIR / name).read_text(encoding="utf-8"))


def _exact_hd_rates(hd_data: dict[str, Any], method: str) -> dict[str, float]:
    runs = [r for r in hd_data["task_runs"] if r["method"] == method]
    n = max(1, len(runs))
    evr = 100.0 * sum(1 for r in runs if r["executable"]) / n
    cef = 100.0 * sum(1 for r in runs if r["claim_faithful"]) / n
    beyond = 100.0 * sum(1 for r in runs if r["beyond_target"]) / n
    return {"evr": evr, "cef": cef, "beyond": beyond}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "figures"))
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    hd_main = _load("hidden_discovery_main.json")
    hd_abl = _load("hidden_discovery_ablations.json")
    deep = _load("deep_analyses_oneiros.json")

    methods = ["EvoScientist", "ReAct-Harness", "Self-Refine", "ARIS", "AI-Scientist-v2", "AgentLab", "ONEIROS"]
    colors_m = ["#14B8A6", "#94A3B8", "#64748B", "#E05A47", "#F59E0B", "#0EA5E9", "#1D4ED8"]
    rates = {m: _exact_hd_rates(hd_main, m) for m in methods}

    # Figure 1: Main TADS + EVR/CEF contrast
    fig, axes = plt.subplots(1, 2, figsize=(7.8, 2.85))
    tads_vals = [hd_main["summary"][m]["tads_mean"] for m in methods]
    axes[0].bar(range(len(methods)), tads_vals, color=colors_m, edgecolor="#1E293B", linewidth=0.7)
    axes[0].axhline(50.0, color="#DC2626", linestyle="--", linewidth=1.0, label="Target Parity (50.00)")
    axes[0].set_xticks(range(len(methods)), methods, rotation=24, ha="right", fontsize=7.6)
    axes[0].set_ylabel("Mean TADS")
    axes[0].set_title("(a) Discovery on HiddenDiscovery-12")
    axes[0].legend(loc="upper left", fontsize=7.0)

    xs = list(range(len(methods)))
    w = 0.36
    axes[1].bar([x - w / 2 for x in xs], [rates[m]["evr"] for m in methods], width=w, color="#0D9488", label="EVR (%)")
    axes[1].bar([x + w / 2 for x in xs], [rates[m]["cef"] for m in methods], width=w, color="#1D4ED8", label="CEF (%)")
    axes[1].set_xticks(xs, methods, rotation=24, ha="right", fontsize=7.6)
    axes[1].set_title("(b) Execution & Claim Fidelity")
    axes[1].legend(loc="upper left", fontsize=7.0)
    fig.tight_layout()
    fig.savefig(out_dir / "fig1_intro_contrast.png", dpi=300, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)

    # Figure 4: Ablations (w/o SOAR) + 5-Session Spiral + Micro-Pilot K
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 2.85))
    abl_order = [
        ("ONEIROS", "Full ONEIROS"),
        ("ONEIROS-wo-SMPR", "w/o SMPR"),
        ("ONEIROS-wo-SOAR", "w/o SOAR"),
        ("ONEIROS-wo-CASH", "w/o CASH"),
    ]
    a_labels = [lbl for k, lbl in abl_order]
    a_vals = [hd_abl["summary"][k]["tads_mean"] for k, _ in abl_order]
    y_pos = list(range(len(a_vals)))[::-1]
    axes[0].barh(y_pos, a_vals, color=["#1D4ED8", "#60A5FA", "#60A5FA", "#60A5FA"], height=0.56)
    axes[0].set_yticks(y_pos, a_labels)
    axes[0].axvline(50.0, color="#DC2626", linestyle="--", linewidth=0.9)
    axes[0].set_title("(a) Single-Session Module Ablation")

    spiral = deep["wiki_spiral_sessions"]
    s_xs = [r["session"] for r in spiral]
    axes[1].plot(s_xs, [r["wiki_BestSoFar_tads"] for r in spiral], marker="o", color="#1D4ED8", label="ONEIROS (VECG+Wiki)")
    axes[1].plot(s_xs, [r["stateless_BestSoFar_tads"] for r in spiral], marker="s", linestyle="--", color="#E05A47", label="Stateless")
    axes[1].set_title("(b) Multi-Session Spiral Learning")
    axes[1].legend(loc="lower right", fontsize=7.0)

    pcurve = [r for r in deep["pilot_seed_sensitivity"] if r["pilot_seeds"] >= 1]
    axes[2].plot([r["pilot_seeds"] for r in pcurve], [r["tads_mean"] for r in pcurve], marker="D", color="#0D9488")
    axes[2].set_title("(c) Micro-Pilot Split Sensitivity (K)")
    fig.tight_layout()
    fig.savefig(out_dir / "fig4_ablation_and_spiral.png", dpi=300, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)
    print(f"Generated figures in {out_dir}")


if __name__ == "__main__":
    main()
