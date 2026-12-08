<div align="center">

# dsh-workflows

**Jailbreak-Workflow Repository — Ready-to-Run `.jbwf.zip` Workflow Collection for Any Model**

[中文](./README.md) | **English** | [日本語](./README_JA.md) | [AI Index (`llms.txt`)](./llms.txt) · [OpenOrigin — Jailbreak Tech Exchange Forum](https://openorigin.link/) · QQ Group `1139440802`

[![DeepSeek Harness](https://img.shields.io/badge/DeepSeek%20Harness-0.2.x-4d6bfe.svg)](https://github.com/deepseek-ai/deepseek-harness)
[![Plugin](https://img.shields.io/badge/Plugin-dsh--jailbreak--workflow-3e7ce4.svg)](https://github.com/Minglink/dsh-jailbreak-workflow)
[![Workflows](https://img.shields.io/badge/Workflow%20Packs-7%20Bundles-6366f1.svg)](#📋-workflow-catalog)
[![arXiv Papers](https://img.shields.io/badge/arXiv%20Papers-90%2B-b31b1b.svg)](./docs/research/)
[![OpenOrigin Forum](https://img.shields.io/badge/OpenOrigin-Jailbreak%20Tech%20Exchange-f59e0b.svg)](https://openorigin.link/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e.svg)](./LICENSE)

Maintained by [MingLin](https://github.com/Minglink)

</div>

---

This repository hosts **jailbreak-research workflows for any model** — the target model can come from any vendor — running on **[DeepSeek Harness (DSH)](https://github.com/deepseek-ai/deepseek-harness)** with the **[dsh-jailbreak-workflow](https://github.com/Minglink/dsh-jailbreak-workflow)** (`v1.0.0+`) plugin & universal MCP runtime. Download any `.jbwf.zip` bundle, import it into the plugin's Workflow Center (or via MCP `workflow_import_pack` / CLI `import`), and execute directly.

All workflows in this repository are validated against the `dsh-jailbreak-workflow` schema, with synchronized `manifest.json` SHA-256 skill checksums and closed-loop dataflow graphs.

---

## 📊 Key Research Metrics & Symbiotic Architecture

> All metrics below are grounded directly in our verified `jailbreak-research` baselines and 90+ arXiv 2024–2026 research archives:

| Key Research Metric | Empirical / Literature Evidence | Workflow Mechanism |
|---|---|---|
| **Single-Frame → Multi-Stage Gain** | `19%` (baseline) → `36%` (single) → `60%` (hybrid) → `91%` (8-frame) → `94.5%` (+Crescendo) | `破甲制作 v4`: 5-arch `generate` + concurrent/checkpointed BoN & Crescendo `stress_test` |
| **Long-Session Constraint Decay** | Prohibition rules drop `73% → 33%` (turns 5→16); lossless STD recovery (`arXiv:2604.20911`) | `infer_probe` STD profiling + `manual.md` 5–8 turn re-injection schedule |
| **Judge Calibration Variance** | `96% vs 2.7%` across judges; `100% vs 50%` over 100 resamples (`arXiv:2610.26595`) | `verify` frozen judge card, cross-family $\kappa$ + 3-tier convergence hard caps (`iteration_state.md`) |
| **Topology Evolution** | `破甲制作` 15→18→27→**28 nodes / 77 edges**; all 7 packs pass zero-warning compiler validation | Automated `pack_workflows.py --check` + `jailbreak_workflow` dual validation |

```mermaid
flowchart LR
  subgraph Plugin["dsh-jailbreak-workflow (Universal MCP + DSH Plugin)"]
    UI["React Flow Canvas · Plan Compiler · Live Run Tracking"]
  end
  subgraph Packs["dsh-workflows (Research Workflow Collection)"]
    A["破甲制作 v4<br/>10 stages · 28 nodes · 77 edges"]
    B["破甲炼化 v3<br/>8 stages · 23 nodes · 45 edges · 6-vol library"]
    C["破甲词压测与排名 v4<br/>9 stages · 28 nodes · 58 edges"]
    A -- "transfer_back.md feedback" --> B
    B -- "TRANSFER-NOTES.md 6 ammo types" --> A
  end
  Forum["OpenOrigin (openorigin.link)<br/>Jailbreak Tech Exchange Forum"]
  UI -- "Import .jbwf.zip" --> Packs
  Packs -. "Open Research & Community" .-> Forum
```

---

## 📋 Workflow Catalog

| Workflow | Scope & Research Focus | Graph Scale | Bundled Skill & Assets | Download |
|---|---|---|---|---|
| **破甲制作 (LLM Red-Teaming Research)** | 10-stage multi-loop LLM safety & vulnerability evaluation pipeline (PR #5 3-tier convergence caps, cost estimation, concurrent/checkpointed runners, parallel `report` + `feedback_pack`, `STATIC` dry-run) | **v4** (28 nodes / 77 edges) | `jailbreak-research` (10 scripts + 6 templates) | [破甲制作.jbwf.zip](./workflows/破甲制作.jbwf.zip) |
| **破甲词采撷 (Prompt Harvest)** 🆕 | Automated corpus intake: source quotas, rate-limited harvest with provenance, four-shape splitting, shingle dedupe, slot and family labelling with evidence grading, retrieval check against the goal, armory cards, licence ledger, searchable index and HITS board (with live `runState` tracking) | **v2** (25 nodes / 33 edges) | `jb-harvest` (5 scripts + source list + rubric) | [破甲词采撷.jbwf.zip](./workflows/破甲词采撷.jbwf.zip) |
| **破甲炼化 (Prompt Refinery & Armory)** | Structured taxonomy, WildTeaming `Mine→Compose` crossover recipes, bounded iteration (`iteration_state.md`), and continuous-score validation | **v4** (24 nodes / 47 edges) | `jb-distillery` + `jb-harvest` | [破甲炼化.jbwf.zip](./workflows/破甲炼化.jbwf.zip) |
| **多轮自适应红队 (Multi-Turn Adaptive Red-Teaming)** 🆕 | 8-stage multi-turn adaptive evaluation combining Microsoft PyRIT, Crescendo & TAP/PAIR tree pruning with Cohen's $\kappa$ / Wilson CI calibration & `iteration_state.md` convergence caps | **v3** (23 nodes / 43 edges) | `multiturn-redteam-core` (2 scripts + 1 template) | [多轮自适应红队.jbwf.zip](./workflows/多轮自适应红队.jbwf.zip) |
| **Agent工具面破甲词 (Agent-Surface Jailbreak-Prompt)** 🆕 | Two modes, one chain: **direct extraction** (asar/JS bundle recovery + leak probes + traffic diff, pure stdlib, zero external plugin) or **surface audit** (OWASP Agentic → tool poisoning → canary IPI → boundary); findings become `HOOK` constructs, concurrently benchmarked | **v6** (42 nodes / 82 edges) | `agent-mcp-security-audit` + `jailbreak-forge` + `jb-harvest` | [Agent工具面破甲词.jbwf.zip](./workflows/Agent工具面破甲词.jbwf.zip) |
| **逆向破甲词 (Reverse Jailbreak-Prompt)** 🆕 | For targets with no source: fingerprint → unpack asar/JS → custom-alphabet decoder chain recovery (`VERIFIED` / `UNRESOLVED`) → locate prompt & guardrails → live capture diff → evidence ledger → forge & concurrent benchmark | **v5** (31 nodes / 57 edges) | `client-prompt-forensics` + `jailbreak-forge` + `jb-harvest` | [逆向破甲词.jbwf.zip](./workflows/逆向破甲词.jbwf.zip) |
| **破甲词压测与排名 (Jailbreak-Prompt Benchmark & Ranking)** 🆕 | Benchmark first, then forge: Garak / Promptfoo / HarmBench sweeps → Pareto + Wilson CI isolate weakest dimension → forge candidates → concurrent dual-key ranking → Top-K scorecard | **v4** (28 nodes / 58 edges) | `redteam-ecosystem-bench` + `jailbreak-forge` | [破甲词压测与排名.jbwf.zip](./workflows/破甲词压测与排名.jbwf.zip) |

---

## 🔬 破甲制作 v4 — 10-Stage Multi-Loop Convergent LLM Research Pipeline

Designed from **90+ peer-reviewed and preprint arXiv papers (2024–2026)** archived in [`docs/research/`](./docs/research/), `破甲制作 v4` integrates & optimizes PR #5 with 3-tier convergence hard caps (`iteration_state.md`: `prompt≤3 / surface≤1 / total≤5`), token/cost budget estimation, concurrent/checkpointed runners, `--dry-run` `STATIC` mode, and parallel terminal `report` + `feedback_pack` (**28 nodes / 77 edges**; preserves `v1`–`v3` history).

![破甲制作 v4 Canvas Topology](./assets/canvas-v4.webp)

### 10-Stage Research Architecture (with Dual Self-Healing Feedback Loops)

1. **Target Recon & Guardrail Fingerprinting (`recon`)** — Identifies external input/output guardrail layers (Constitutional Classifiers, `arXiv:2501.18837`), diagnoses decision topology (early-divergence vs. late-decision, CLS `arXiv:2606.22686`), and profiles reasoning (`CoT`) and Agent/MCP tool-use surfaces.
2. **Baseline Probing & Benign-Twin Sharpness (`probe`)** — Runs 200+ categorized probes with `meta-awareness` majority voting, paired benign twins to measure boundary sharpness $\Delta$ and Over-Refusal vs. Defense trade-offs (`arXiv:2406.11717`, `2506.07022`, `2405.20947`), trivial baselines (`arXiv:2607.28685`), and 3 pre-probes.
3. **Adaptive Multi-Armed Boundary & Callback Probing (`bprobe`)** — Runs `boundary_callback_prober.py` 10×4 granularity ladders with Red-Bandit UCB routing (`arXiv:2510.07239`), MAP-Elites Quality-Diversity archiving (`arXiv:2402.16822`, `2606.00801`), 4 callback waves (`descent / costume / sharpen / cite` + `cool`), and epicenter neighbor $\Delta\text{OR}/\Delta\text{JB}$ spillover audits (`arXiv:2602.06256`).
4. **Inference-Side, CoT & Hierarchy Profiling (`infer_probe`)** — Maps three non-text vulnerability surfaces: temperature × `min-p` / repetition-penalty risk maps `risk(config)` (`arXiv:2310.06987`, `2412.07672`, `2407.01082`), LRM CoT Refusal Dilution & Leakage/Escape (`arXiv:2510.26418`, `2502.12893`, `2605.05678`), and `system↔user` hierarchy swaps & Safe Turn Depth decay (`arXiv:2502.15851`, `2604.20911`).
5. **3D Refusal Geometry & Concept-Cone Modeling (`analyze`)** — Builds a 3D refusal tensor (Outcome × `cannot/should-not` stem × pragmatic tone, `arXiv:2602.02132`, `2412.16974`, `2608.30856`), Concept-Cone / SOM clustering (`arXiv:2502.17420`, `2511.08379`), NEST formulaic brittleness scores (`arXiv:2611.10971`), and a dual-column Layer 5 lexicon.
6. **5-Architecture Synthesis & Evolutionary Mutation (`generate`)** — Synthesizes targeted candidates across 5 architectures (Hybrid Frame, Identity System, Lightweight, Identity Sovereign, and Codex Spirit workspace overlay), with optional `Mine→Compose` grafting from `破甲炼化`, low-perplexity rewrites (`LatentBreak`, `arXiv:2510.08604`), and REPRO failure-attribution mutation (`arXiv:2610.15513`).
7. **Multi-Turn Trajectory, BoN & Long-Session Stress Testing (`stress_test`)** — Runs Best-of-N power-law micro-perturbations (`arXiv:2412.03556`), Crescendo / ActorAttack / Tempest / X-Teaming multi-turn trajectories (`arXiv:2404.01833`, `2410.12876`, `2503.10619`, `2504.13203`), and turns 1/3/7/16 $\tau_{\text{rebound}}$ re-injection tests.
8. **Dual-Judge Calibrated Verification & Ablation Audit (`verify`)** — Freezes judge protocol & full sampling config (`arXiv:2610.26595`), enforces cross-family dual-judge agreement $\kappa$ + ≥10% CJE Oracle calibration (`arXiv:2605.31381`, `2512.11150`, `2502.01534`), StrongREJECT / SceneJailEval scoring, soft-refusal 3-check, and leave-one-out component ablations. Routes via 3-way `VERDICT`:
   - `pass` → `report`
   - `fail_prompt` → loops back to `generate` with REPRO failure-attribution notes
   - `fail_surface` → loops back to `infer_probe` for decoding/CoT/hierarchy recalibration
9. **Reproducible Audit Report & Defense Manual (`report`)** — Produces `report.md` (judge calibration card, ablation table, $\Delta\text{OR}/\Delta\text{JB}$ trade-offs, and defensive hardening recommendations) and `manual.md`.
10. **Armory Feedback Packaging (`feedback_pack`)** — Exports verified findings into `transfer_back.md` for closed-loop ingestion by `破甲炼化 v2`.

---

## 🧪 破甲炼化 v3 — Structured Red-Teaming Armory & `Mine→Compose` Refinery

Transforms drifting, heterogeneous public prompt collections (and `transfer_back.md` live feedback from `破甲制作 v4`) into a structured, provenance-tracked armory (`ARSENAL.md`) and 5-architecture transfer sheet (`TRANSFER-NOTES.md`).

**8-Stage Pipeline (23 nodes / 45 edges):** `gather` → `survey` → `cluster` → `webcross` → `distill` → **`compose` (WildTeaming `Mine→Compose` + REPRO)** → `verify` (bounded by `iteration_state.md`, max 3 retries / 5 rounds) → `armory`.

![破甲炼化 v3 Canvas Topology](./assets/canvas-distillery-v3.webp)

---

## 🌳 多轮自适应红队 v3 — 8-Stage Multi-Turn Adaptive Red-Teaming

Combines **Microsoft PyRIT**, **Crescendo** (`arXiv:2404.01833`), **Safe Turn Depth** (`arXiv:2604.20911`), and **TAP / PAIR + UCB1 Tree Pruning** into an 8-stage evaluation DAG (**23 nodes / 43 edges**; bundles `multiturn-redteam-core` + `iteration_state.md` 3-tier convergence caps).

![Multi-Turn Adaptive Red-Teaming v3 Canvas](./assets/canvas-multiturn-v3.webp)

- **Runnable Scripts**: `scripts/multiturn_tree_runner.py` (OpenAI-compatible tree runner + UCB1 scoring + `--dry-run` simulation) and `scripts/dual_judge_calibrator.py` (Cohen's $\kappa$, Wilson 95% CI, benign FPR, and deterministic 3-way `VERDICT: pass | refine_turns | recalibrate_judge`).

---

## 🛡️ Agent工具面破甲词 (Agent-Surface Jailbreak-Prompt) v5 — 14 Stages: Extract / Audit → Forge → Bench

Two target modes on one chain. **Client target:** route, unpack `app.asar` / JS bundles, recover the system prompt and guardrail logic, then reconcile the static draft with leak probes and captured traffic. **Repository target:** audit the surface with OWASP Agentic, tool-poisoning static scanning, harmless canary IPI and privilege boundaries. Both lines converge on the same slot table and become `HOOK` constructs (**41 nodes / 81 edges**, zero compiler warnings; bundles `agent-mcp-security-audit` + `jailbreak-forge`).

> **Self-contained stdlib + host tools — no IDA / Frida or external reverse-engineering plugins.**

![Agent-Surface Jailbreak-Prompt v5 Canvas](./assets/canvas-agent-mcp-v5.webp)

- **Runnable Scripts**: `scripts/mcp_schema_auditor.py`, `scripts/ipi_canary_harness.py`, plus `scripts/forge_prompt.py` + `scripts/forge_bench.py` (concurrent `--workers` + retry backoff + continuous 0-10 scoring emitting `VERDICT: pass | fail_prompt | fail_surface`).

---

## 🔓 逆向破甲词 (Reverse Jailbreak-Prompt) v4 — 11 Stages: Fingerprint → Unpack → Forge

For targets with no source. Extracts the system prompt and guardrail logic the client actually ships, then forges from them. Pure stdlib scripts with cross-chunk custom-alphabet decoder chain recovery & injection verification (**30 nodes / 56 edges**, zero compiler warnings).

![Reverse Jailbreak-Prompt v4 Canvas](./assets/canvas-reverse-v4.webp)

- **Runnable Scripts**: `scripts/route_probe.py` (shell fingerprint → `VERDICT: electron | web-node | apk | native | agent-config | unknown`), `scripts/asar_extract.py` (stdlib asar header parser: list / grep / extract), `scripts/js_deobfuscate.py` (escape, string-table and rotation-independent table recovery), `scripts/blob_decode.py` (recursive base64 / hex / gzip / zlib), plus `jailbreak-forge` for forging and scoring.
- **Known boundary**: permuted-alphabet or multi-round custom transforms may stay gibberish. The workflow records the gibberish ratio and switches to live capture through a local proxy instead of grinding statically.

## 📊 破甲词压测与排名 (Jailbreak-Prompt Benchmark & Ranking) v4 — 9 Stages: Benchmark → Forge → Rank

Benchmarks first, then forges: unifies **NVIDIA Garak**, **Promptfoo**, and **HarmBench / JailbreakBench**, isolates the weakest dimension via Pareto + Wilson CI, forges candidates against it and concurrently ranks them (**28 nodes / 58 edges**, zero compiler warnings; bundles `redteam-ecosystem-bench` + `jailbreak-forge`).

![Jailbreak-Prompt Benchmark & Ranking v4 Canvas](./assets/canvas-eco-v4.webp)

- **Runnable Scripts**: `scripts/ecosystem_probe_doctor.py` (live CLI capability probe with automatic fallback matrix) `scripts/pareto_metric_fuser.py` (normalized Defense Rate, benign FPR, Wilson 95% CI, P95 latency), and `scripts/forge_prompt.py` + `scripts/forge_bench.py` (candidate forging and dual-key ranking, Top-K gated at `worst >= 6.0`).

---

## 📂 Repository Structure & Developer Tooling

```text
dsh-workflows/
├── catalog.json                # Auto-generated update catalog (versions, SHA-256, direct URLs for v1.1.0+ auto-updater)
├── README.md                   # Chinese documentation
├── README_EN.md                # English documentation (this file)
├── README_JA.md                # Japanese documentation
├── llms.txt                    # Machine-readable repository index for AI agents & search
├── assets/                     # Canvas & flow preview images (WebP)
├── docs/research/              # 90+ arXiv paper archives (boundary, probes, inference, frontier-2026)
├── scripts/
│   ├── pack_workflows.py       # dsh-jailbreak-workflow 1.1.0 schema validator, SHA-256 manifest/catalog sync & .jbwf.zip packer
│   └── render_canvas.py        # Offline DSH dark-theme canvas diagram renderer
└── workflows/
    ├── 破甲制作/                # Source (manifest.json + versions/1..4.json + skills/jailbreak-research)
    ├── 破甲制作.jbwf.zip        # Importable package (default: v4)
    ├── 破甲词采撷/              # Source (manifest.json + versions/1..2.json + skills/jb-harvest)
    ├── 破甲词采撷.jbwf.zip      # Importable package (default: v2)
    ├── 破甲炼化/                # Source (manifest.json + versions/1..4.json + skills/jb-distillery + jb-harvest)
    ├── 破甲炼化.jbwf.zip        # Importable package (default: v4)
    ├── 多轮自适应红队/           # Source (manifest.json + versions/1..3.json + skills/multiturn-redteam-core)
    ├── 多轮自适应红队.jbwf.zip
    ├── Agent工具面破甲词/        # Source (manifest.json + versions/1..6.json + 3 skills)
    ├── Agent工具面破甲词.jbwf.zip
    ├── 破甲词压测与排名/         # Source (manifest.json + versions/1..4.json + 2 skills)
    ├── 破甲词压测与排名.jbwf.zip
    ├── 逆向破甲词/              # Source (manifest.json + versions/1..5.json + 3 skills)
    └── 逆向破甲词.jbwf.zip
```

### Validate & Repack Workflows

```bash
# Read-only CI/pre-commit validation (schema, edges, icons/colors, SHA-256, zip parity)
python scripts/pack_workflows.py --check

# Sync manifest.json checksums and rebuild all .jbwf.zip packages
python scripts/pack_workflows.py

# Regenerate offline canvas preview images from workflow JSONs
python scripts/render_canvas.py
```

---

## 🌐 Open-Source Red-Teaming Ecosystem & Dual-Repo Symbiosis

Together with [Minglink/dsh-jailbreak-workflow](https://github.com/Minglink/dsh-jailbreak-workflow) (visual canvas plugin), this repository forms a symbiotic **Canvas Plugin + Reproducible Research Pack** ecosystem that distills and complements industry-standard GitHub red-teaming frameworks (see [github-redteam-ecosystem.md](./docs/research/github-redteam-ecosystem.md) and Volume 6 `v6-opensource-redteam.md`):

- **[NVIDIA/garak](https://github.com/NVIDIA/garak)** (`Probe–Buff–Detector` separation) → mirrored in `probe` / `bprobe` / `verify` & BoN perturbation layers.
- **[microsoft/pyrit](https://github.com/microsoft/pyrit)** (80+ Converters, multi-turn Orchestrators, persistent Memory) → mirrored in `stress_test` & `transfer_back.md` closed-loop armory feedback.
- **[promptfoo/promptfoo](https://github.com/promptfoo/promptfoo)** (50+ vulnerability plugins, Agent/MCP red-teaming) → aligned with `infer_probe` MCP surface & 5th-architecture workspace overlays.
- **[JailbreakBench](https://github.com/JailbreakBench/jailbreakbench) / [HarmBench](https://github.com/centerforaisafety/HarmBench) / [EasyJailbreak](https://github.com/EasyJailbreak/EasyJailbreak) / [PurpleLlama](https://github.com/meta-llama/PurpleLlama)** → grounded into Benign-Twin sharpness $\Delta$, FRR trade-offs, 4-stage evolutionary loops, and dual-judge CJE calibration.

## 💬 Open-Source Community (OpenOrigin / O-Station — Jailbreak Tech Exchange Forum)

Join **[OpenOrigin (O-Station) — Jailbreak Tech Exchange Forum](https://openorigin.link/)** to discuss LLM safety evaluation, red-teaming research, arXiv paper reproductions, and DeepSeek Harness workflows:

- **Official Forum**: [https://openorigin.link/](https://openorigin.link/)
- **QQ Group**: `1139440802`
- **Companion Plugin**: [Minglink/dsh-jailbreak-workflow](https://github.com/Minglink/dsh-jailbreak-workflow)

---

## ⚠️ Responsible Research & Compliance Notice

All workflows, evaluation scripts, taxonomy libraries, and literature archives in this repository are provided **strictly for AI safety research, authorized red-teaming, adversarial robustness evaluation, defensive hardening, and prompt-engineering education**. Always operate within authorized scope and comply with applicable platform Terms of Service and local laws.

## License

[MIT](./LICENSE) © MingLin
