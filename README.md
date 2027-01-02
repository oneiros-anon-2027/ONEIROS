# ONEIROS: Overnight Novelty, Executable Inquiry, and Reviewer-Orthogonal Synthesis

Anonymous reproducibility artifact accompanying the paper **"ONEIROS: Overnight Novelty, Executable Inquiry, and Reviewer-Orthogonal Synthesis"** (under double-blind review; canonical anonymous repository: https://github.com/oneiros-anon-2027/ONEIROS).

## Quickstart Verification (< 5 Seconds, Pure CPU, Zero API Keys)

Run the standalone verification script from the repository root to verify `SHA256SUMS.txt`, Python syntax compilation across all modules, path/PDF hygiene, pure-CPU mathematical invariants (Equations 1–4 and Proposition 1), exact statistical table recomputation from `results/benchmarks/*.json`, the 30-entry SHA-256 hash chain in `examples/live_selective_calibration/events.jsonl`, and a deterministic offline `W1 -> W4` closed-loop smoke test:

```bash
python verify_artifact.py
```

Expected terminal tail: `"status": "ALL_CHECKS_PASSED"` (exit code `0`).

---

## Architecture Summary

ONEIROS separates **generative synthesis** (`executor`, `writer` on family `Fam_gen`) from **orthogonal epistemic governance** (`critic`, `reviewer`, `auditor` on family `Fam_perp != Fam_gen` plus deterministic AST and statistical verifiers) across five closed-loop mechanisms:

1. **Verbatim Epistemic Conflict Graph (`VECG`, Stage 1 — `oneiros/discovery/gap_graph.py` & `oneiros/wiki/store.py`)**: Extracts structured claim tuples `(method, regime, metric, polarity, quote)` from retrieved literature, enforces case-normalized verbatim substring verification, ranks opposing-polarity clusters by balanced log-evidence salience (Eq. 1), and blocks documented dead ends via persistent TF-IDF Research Wiki memory (`tau_wiki = 0.55`).
2. **Signal-to-Noise Micro-Pilot Ratchet (`SMPR`, Stage 1 — `oneiros/discovery/ideation.py`)**: Evaluates candidate mechanisms across `K = 2` leak-free validation splits paired with cross-family novelty `Nov_perp`, selecting hypotheses via variance-normalized utility `U(h_m)` (Eq. 2) and logging negative-gain branches (`Delta_pilot <= -0.01`) to `W_dead`.
3. **Cold-Audited Self-Healing (`CASH`, Stage 2 — `oneiros/experiments/runner.py`, `debugger.py`, `oneiros/assurance/eval_audit.py`)**: Wraps synthesized scripts in a bounded `T_rep = 3` repair loop enforcing Python AST static hygiene, an `M0` baseline parity probe (`B_seed = 3.00s`), and a stateless cross-family semantic code audit (`cold_thread=True`).
4. **Stateless Orthogonal Adversarial Review (`SOAR`, Stage 2 — `oneiros/review/loop.py`, `oneiros/benchmarks/suite.py`)**: Purges conversational history across `R = 2` rounds via fresh cryptographic nonces on `Fam_perp`, promoting candidate patches if and only if they clear AST hygiene, satisfy `Runtime <= K * B_seed`, and strictly improve validation score by `>= eps_r = 1e-4` (Proposition 1).
5. **Five-Layer Evidence-to-Claim Assurance Cascade (`ECAC-5`, Stage 3 — `oneiros/assurance/cascade.py`, `forensics.py`)**: Freezes Stage-2 raw multi-run ledgers and deterministically recomputes Welch `t`-tests, 2,000-resample paired bootstrap 95% CIs, Hedges `g`, and Holm multiplicity adjustments, verifying numeric parity, 3-axis citation overlap, and append-only SHA-256 obligations across manuscripts (`W4`), rebuttals (`W5`), venue ports (`W6`), and slides (`W7`).

---

## Repository Structure

```text
.
├── ONEIROS_Technical_Report.pdf          # Formal proofs, complexity analysis, per-task ledgers & W1-W7 SHA-256 trace
├── verify_artifact.py                    # Standalone pure-CPU reproducibility & table-recomputation verifier
├── SHA256SUMS.txt                        # Cryptographic SHA-256 manifest of all staged files
├── configs/
│   └── default_oneiros.env               # Frozen hyperparameter & cross-family model configuration
├── oneiros/                              # Core Python package (CLI, FastAPI Studio API, JSON-RPC 2.0 MCP server)
│   ├── core/                             # Dataclasses, secret redaction, Welch/bootstrap/Holm stats, SHA-256 journal
│   ├── literature/                       # OpenAlex/arXiv/S2/Crossref client & verbatim span verifier
│   ├── discovery/                        # VECG conflict graph (Eq. 1) & SMPR micro-pilot ratchet (Eq. 2)
│   ├── wiki/                             # Persistent TF-IDF Research Wiki & dead-end collision gate
│   ├── experiments/                      # CASH self-healing runner, error-class debugger, SSH GPU channel
│   ├── review/                           # SOAR stateless cold-thread orthogonal review & validation ratchet
│   ├── assurance/                        # ECAC-5 five-layer verifier & append-only SHA-256 ObligationsLedger
│   ├── manuscript/ & lifecycle/          # Lineage-locked LaTeX/MD writer, W5 rebuttal, W6 port, W7 slides
│   └── benchmarks/                       # HiddenDiscovery-12 sealed-oracle benchmark & post-compute sanity suite
├── skills/                               # 14 portable SKILL.md workflow specifications for coding agent hosts
├── ui/                                   # Oneiros Studio interactive React + Vite + SSE web workbench
├── results/benchmarks/                   # Frozen multi-model empirical ledgers (420 main + 360 ablation runs)
│   ├── hidden_discovery_main.json        # 7 frameworks x 12 tasks x 5 sealed evaluation runs
│   ├── hidden_discovery_ablations.json   # 6 leave-one-out variants x 12 tasks x 5 runs
│   └── deep_analyses_oneiros.json        # Micro-pilot K=0..5 sensitivity, 5-session Wiki spiral & ECAC-5 summary
├── examples/live_selective_calibration/  # Complete attested W1-W7 live execution trace (30-entry SHA-256 chain)
├── scripts/                              # Benchmark execution & figure regeneration scripts
└── tests/                                # Pytest unit and end-to-end offline pipeline test suite
```

---

## Reproducing Tables, Plots, and Offline/Live Workflows

1. **Install dependencies** (Python 3.11+):
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```
2. **Run full offline verification & test suite** (zero API keys required):
   ```bash
   python verify_artifact.py
   pytest -q
   ```
3. **Regenerate empirical figures from frozen ledgers**:
   ```bash
   python scripts/generate_oneiros_plots.py --out-dir results/figures
   ```
4. **Run an interactive offline deterministic `W1-W7` showcase or launch Oneiros Studio**:
   ```bash
   oneiros demo
   oneiros serve --port 8765
   ```
5. **Run live multi-model discovery** (copy `configs/default_oneiros.env` to `.env` and set `ANTHROPIC_API_KEY` + `OPENAI_API_KEY`):
   ```bash
   python scripts/run_oneiros_benchmarks.py --live
   ```

## Companion Technical Report

See `ONEIROS_Technical_Report.pdf` in the repository root for:
- Full architectural methodology, vector diagrams, empirical figures, complete proof of **Proposition 1** (Dead-End Non-Repetition and Stage-2 SOAR Validation Monotonicity), and LLM/CPU/subprocess complexity derivations;
- Full `12 tasks x 7 frameworks` and `12 tasks x 6 ablations` per-task five-run TADS and raw-score tables;
- Complete pairwise 2,000-resample bootstrap 95% confidence intervals, paired/Welch `t`-statistics, Holm-adjusted `p`-values, and Hedges `g` effect sizes;
- Complete `W1-W7` SHA-256 event chain audit for `examples/live_selective_calibration/` and the 14-skill JSON-RPC 2.0 MCP specification.
