# Artifact evaluation guide

This guide is for the artifact of *QICK the KAN: An Automated Framework for Generating
QICK-Compatible KAN-Based Qubit Readout Systems* (ISFPGA '27). It lists what the artifact
contains, the paper's claims and the experiments that check them, the expected results, and how
far each part can be checked without a GPU, the datasets or a Vivado license.

## 1. Contents

| Path | What it is |
|---|---|
| `configs/`, `scripts/run_flow.sh` | one config per headline experiment (dataset, part, clock, area/latency targets, objective, budget) and the script that runs the whole flow from it |
| `de_kanele_multiqubit.py`, `kanele_core.py`, `train_kanele.py`, `multiqubit.py`, `fits/` | design-space search, hardware cost models (fitted to post-route results), KAN training |
| `rtl/` | RTL emitter (SystemVerilog matched filters, VHDL KAN core, argmax, window-gated tops), golden models, GHDL and Verilator testbenches |
| `vivado/` | out-of-context Vivado implementation bundle builder and runner |
| `tools/`, `scripts/` | dataset caches, retraining, test evaluation, pricing, result comparison; one script per flow step |
| `designs/` | **the RTL and memory files of the paper's seven headline designs** (Table 8), each with its manifest, cost-model prediction, design vector and simulation vectors (`designs/README.md`) |
| `third_party/kanele/` | unmodified copy of KANELÉ (MIT license), which QICK-KAN builds on |

Not included:

* **The MIT dataset** (Lienhard et al., *Phys. Rev. Applied* 17, 014024, 2022) is not ours to
  redistribute; it is available from its authors on request. Everything that does not train or
  score on it (the shipped MIT designs, their simulation and their implementation) works without it.
  The MIT designs' simulation vectors are synthetic (Section 7); the Fermilab design's are real shots.
* **The Fermilab dataset** (Di Guglielmo et al., Zenodo
  [10.5281/zenodo.14427490](https://doi.org/10.5281/zenodo.14427490), CC-BY-4.0) is public and
  is downloaded by `tools/build_fermilab_cache.py --download`.
* **Vivado** (AMD, proprietary) is needed only for post-route area and timing.
* **Outside the artifact:** the in-system QICK measurements of Section 5.7 (they need a ZCU216 with
  QICK firmware), the ablation and scaling results of Section 5.8, the held-out component errors
  of the cost-model fits (Section 5.6, first sentence), and the prior-work numbers, which are
  taken from the cited papers.

## 2. Claims and where they are checked

| # | Claim (paper section / table) | Checked by | Needs |
|---|---|---|---|
| C1 | MIT Joint: F5Q 0.9076, F4Q 0.9543; 8,077 LUT / 10 DSP / 0 BRAM; 7 cycles = 22.8 ns (5.1, Tables 4, 5) | E2 (hardware), E4 (fidelity) | Vivado; MIT data |
| C2 | MIT Per-Qubit: F5Q 0.9005, F4Q 0.9504; 800–1,349 LUT + 2 DSP per qubit, 5,509 in total; ≤ 19.5 ns each (5.2, Tables 4, 6) | E2, E4 | Vivado; MIT data |
| C3 | Fermilab Single-Qubit: F 0.9616; 678 LUT / 257 FF / 2 DSP / 0 BRAM; 5 cycles = 16.3 ns (5.3, Tables 4, 7) | E2, E3 | Vivado; GPU |
| C4 | The selected designs' parameters and active edges (5.5, Table 8) | E1 (`manifest.json`, `design.json`) | nothing |
| C5 | All seven designs meet 307.2 MHz (period ≤ 3.255 ns); predicted LUTs within 6.3 % on every design and 2.2 % on average; DSP and cycle counts exact (5.6, Table 9) | E2 | Vivado |
| C6 | The RTL is bit-exact: in simulation its decisions equal the quantized model's, at the priced latency (Section 3.5, steps 3–4; steps 1–2, table and fold, hold by construction of the emitter) | E1 (shipped designs); `--sim` in E3/E4 (re-emitted designs) | nothing |
| C7 | Shorter windows, retrained: MIT Joint F5Q 0.763 / 0.875 / 0.897 at 200 / 400 / 600 ns; MIT Per-Qubit 0.762 at 200 ns to 0.892 at 600 ns; Fermilab 0.652 / 0.865 / 0.940 (5.4, Figures 8, 9) | E3, E4 | GPU; MIT data |
| C8 | The flow is automatic, from labeled traces to verified RTL: search → full-budget retraining of the ten best → five-seed retrain → test → RTL → verification → Vivado (3.1, 3.4, 3.5), driven by the dataset, the device and the search goals (Section 3.1, Table 2, Eqs. 8–12) | E3, E4 (`scripts/run_flow.sh`) | GPU |

## 3. Requirements

* **OS:** Linux x86-64 (tested on Ubuntu 22.04).
* **Software:** conda; the two environments in `environment.yml` (Python 3.10, PyTorch 2.8,
  Brevitas 0.12.1) and `environment-sim.yml` (Verilator 4.228, pyverilator 0.7.0, with the one-line
  patch in `README.md`); GHDL 4.1.0; for E2, Vivado 2022.2 with a license that includes the
  `xczu49dr-ffvf1760-2-e` (Zynq UltraScale+ RFSoC) part.
* **Hardware:** E1 and E2 run on CPU (8 GB RAM). E3/E4 training runs on NVIDIA GPUs (CUDA 12); a
  CPU works for retraining but is much slower. Each training process holds about 24 GB of RAM on
  the Fermilab dataset, and the five seeds of a retrain run in parallel (about 120 GB); with less
  memory, run them a few at a time with `QK_SEEDS` (e.g. `QK_SEEDS="777 778"`). The paper's
  searches used six GPUs.
* **Disk:** about 2 GB for the environments; Fermilab 12.3 GB download + 6 GB cache; MIT 31 GB cache.

## 4. Flow inputs

`scripts/run_flow.sh CONFIG` runs the whole flow for one experiment. A config states what the paper's
flow takes as input (Section 3.1): the dataset and its qubits, the acquisition window, the FPGA part
and clock, and the search goals. `configs/common.env` holds the settings shared by all three
experiments, with the paper's values:

| variable | paper value | meaning |
|---|---|---|
| `QK_TRACKS` | per config | dataset and qubit layout: `lienhard` (MIT, five qubits jointly), `lienhard_q1` … `lienhard_q5` (one MIT qubit), `fermilab`, or `custom` (any cache: `QK_CACHE`, `QK_LAYOUT`, `QK_TS_NS`) |
| `QK_WINDOW_END` | 500 | acquisition window end W, in samples |
| `QK_PART` | `xczu49dr-ffvf1760-2-e` | FPGA part (QICK's ZCU216) |
| `QK_COST_FIT` | `fits/final_area_v12f.json` | area and timing models (Eqs. 9, 11), fitted to post-route results on `QK_PART` |
| `QK_CLOCK_NS` | 3.255 | target clock period (307.2 MHz); a design must meet it (Eq. 12) |
| `QK_OOC_CONSTRAINT_NS` | 3.0 | Vivado out-of-context constraint; achieved period = constraint − WNS |
| `QK_MAX_LUT` | 50,000 | largest pipeline the timing model accepts (Eq. 12) |
| `QK_WEIGHTS` | 0.8,0.1,0.1 | objective weights on fidelity, area and latency (Eq. 8) |
| `QK_AREA_NORM` | 25,000 | area normalization in LUT-equivalents (Eq. 8) |
| `QK_LATENCY_TARGET_NS` | 32 (joint) / 24 (one qubit) | latency normalization T* (Eq. 8) |
| `QK_POP`, `QK_GENS`, `QK_JOBS` | 40, 40, 12 | differential evolution: population, generations, parallel trainings |
| `QK_DE_EPOCHS`, `QK_DE_SUBSAMPLE`, `QK_STAGE2_K` | 12, 150,000, 10 | reduced search budget; finalists retrained at full budget |
| `QK_EPOCHS`, `QK_SEEDS` | 25, 777–781 | final retraining |

`QK_DEVICES` selects the GPUs (`0,1,2` or `cpu`). The search space itself (Table 2) is in
`de_kanele_multiqubit.py`. Every variable can also be set in the shell for a single run.

## 5. Getting started (about 30 minutes, no GPU, no data, no Vivado)

```bash
conda env create -f environment.yml
conda env create -f environment-sim.yml        # then apply the pyverilator patch (README.md, Setup)
conda activate qick-kan
SIM=$(conda info --base)/envs/qick-kan-sim
export QK_HDL_PYTHON=$SIM/bin/python PATH=$PATH:$SIM/bin GHDL=/path/to/ghdl
scripts/check_designs.sh designs/fermilab_1q   # one design, about a minute
```

Expected last line: `1/1 designs pass`. This exercises the tree-only golden model, GHDL and
Verilator; if it passes, the environments are set up correctly.

Once the Fermilab data is in place (E3), a smoke run checks every stage of the flow on CPU with a
tiny budget, about 8 minutes (its fidelities mean nothing):

```bash
QK_DEVICES=cpu scripts/run_flow.sh configs/fermilab_single_qubit.env --smoke
```

## 6. Experiments

### E1 — Bit-exact verification of the seven shipped designs (C4, C6; CPU, about 12 minutes, no data)

```bash
scripts/check_designs.sh                        # all of designs/
```

Expected: `PASS <design>` for each and `7/7 designs pass`. For each design, three independent
checks agree on the same 200 shots: the integer model rebuilt from the tree's own files
(`tools/tree_golden.py`), GHDL on the VHDL KAN core (function and exact streaming latency), and
Verilator on every matched filter, the full chain and both window-gated integration tops (gapless,
gapped and skewed streams, back-to-back and triggered trace framing, negative controls). Logs go to
`runs/check_designs/`. Each design's parameters (Table 8) are in its `design.json` and `manifest.json`.

### E2 — Post-route implementation (C1–C3, C5; Vivado, about 10 minutes)

```bash
source /path/to/Xilinx/Vivado/2022.2/settings64.sh
D=$(ls -d designs/*/ | xargs -n1 basename)
python vivado/build_bundle.py $(printf 'designs/%s ' $D) --names $D \
    --out runs/vivado/designs --no_tar
python vivado/run_campaign.py --root runs/vivado/designs --jobs 7
python tools/compare_predictions.py runs/vivado/designs
```

`build_bundle.py` writes one out-of-context run per design (3.0 ns constraint, the gated
`top_readout_mq_axi` as the top) and collects the cost model's predictions, written by the emitter
into each design's `prediction.json`, into `PREDICTIONS.csv` before any implementation result
exists (add `--sim` to simulate each design again on exactly the packed files). `compare_predictions.py` prints, per design, the
predicted and implemented LUTs of the pipeline (the ~20-LUT window gate is listed separately and
left out, as in Table 9), DSPs, the achievable period and the decision cycles.

Expected with Vivado 2022.2 (Table 9 and `designs/README.md`):

| design | predicted LUT | implemented LUT | error | DSP | period (ns) | cycles |
|---|---|---|---|---|---|---|
| `mit_5q` | 7,807 | 8,056 | −3.1 % | 10 | 3.130 | 7 |
| `mit_1q_q1` | 867 | 880 | −1.5 % | 2 | 2.795 | 5 |
| `mit_1q_q2` | 1,336 | 1,327 | +0.7 % | 2 | 2.770 | 6 |
| `mit_1q_q3` | 1,101 | 1,131 | −2.6 % | 2 | 2.742 | 6 |
| `mit_1q_q4` | 1,203 | 1,283 | −6.3 % | 2 | 2.714 | 6 |
| `mit_1q_q5` | 774 | 778 | −0.6 % | 2 | 2.611 | 5 |
| `fermilab_1q` | 652 | 654 | −0.3 % | 2 | 2.672 | 5 |

Summary line: mean |error| 2.15 %, max 6.27 % (the paper's 2.2 % is the mean of the rounded
per-design errors in Table 9); every period ≤ 3.255 ns; DSP equal to the prediction.
The totals with the window gate are the paper's headline numbers (8,077; 902; 1,349; 1,153; 1,305;
800; 678 LUT). With a different Vivado version or host, LUT counts can move by a few percent and
periods by a few tens of picoseconds (Section 5.6 notes 17 % between two builds of identical RTL for
Q4's filter); the claims hold as long as every period stays ≤ 3.255 ns.

### E3 — Fermilab Single-Qubit from the public data (C3, C6, C7, C8; GPU)

```bash
python tools/build_fermilab_cache.py --download                    # once: 12.3 GB download, ~6 GB cache
```

**E3a — retrain the shipped design (about 13 minutes on one GPU).** Each shipped design's vector is
in its `design.json`. This retrains it with the paper's five seeds, scores the seeds on the full
100,000-shot test split, and emits and verifies its RTL:

```bash
scripts/retrain_design.sh fermilab_1q
cat runs/ckpt/fermilab_1q/test_summary.json      # test_F_mean, test_F_sd
```

Expected: `test_F_mean` 0.9616 (paper: 0.96164, s.d. 0.00003 over five seeds), and 5 decision
cycles in the emitted `manifest.json`. To also simulate the re-emitted RTL (C6):
`scripts/emit_and_verify.sh runs/ckpt/fermilab_1q/winner_s777.pt runs/rtl/fermilab_1q_sim --sim`.

**Shorter windows (C7).** The same design retrained at a window ending at sample W:

```bash
for w in 100 200 300; do scripts/retrain_design.sh fermilab_1q $w; done
```

Expected test fidelity 0.652, 0.865, 0.940 (325, 649, 974 ns).

**E3b — the whole flow (about 1 hour on six GPUs).**

```bash
QK_DEVICES=0,1,2,3,4,5 scripts/run_flow.sh configs/fermilab_single_qubit.env            # add --vivado with Vivado
```

This runs `scripts/search.sh`, `stage2.sh`, `retrain.sh`, `evaluate.sh`, `emit_and_verify.sh` and
`vivado/build_bundle.py` in turn (each can also be run alone) and ends with a summary: test fidelity
over five seeds, the KAN shape and the decision cycles; with `--vivado`, the predicted-versus-
implemented comparison of E2. Changing a variable of Section 4 (for example `QK_CLOCK_NS`,
`QK_AREA_NORM` or `QK_WEIGHTS`) reruns the same flow for another target.

Expected: a design of the same family as `designs/fermilab_1q` (one matched filter, two windows per
quadrature, a 4–8–2 KAN, 5 cycles) at a test fidelity within about 0.001 of 0.9616. The search is
not bitwise reproducible (GPU kernels and the order of parallel evaluations), so it may select a
neighbouring design; the paper reports three search seeds landing between 0.96157 and 0.96167
(Section 5.5).

### E4 — MIT experiments (C1, C2, C7; GPU; requires the MIT data)

With `DRaw_C_Tr_v0.hdf5` and `DRaw_C_Te_v0.hdf5` in `data/raw/lienhard/`:

```bash
python tools/build_lienhard_cache.py                                    # ~31 GB cache
scripts/retrain_design.sh mit_5q                                        # C1
for q in 1 2 3 4 5; do scripts/retrain_design.sh mit_1q_q$q; done       # C2
python tools/combine_per_qubit.py runs/ckpt/mit_1q_q{1,2,3,4,5}
for w in 100 200 300; do scripts/retrain_design.sh mit_5q $w; done      # C7, joint
for w in 100 300; do for q in 1 2 3 4 5; do scripts/retrain_design.sh mit_1q_q$q $w; done
  python tools/combine_per_qubit.py runs/ckpt/mit_1q_q{1,2,3,4,5}_w$w; done   # C7, per qubit
```

Expected: `mit_5q` F5Q 0.9076 (per qubit 0.9695 / 0.7427 / 0.9371 / 0.9429 / 0.9679, Table 5);
per-qubit designs 0.9681 / 0.7256 / 0.9243 / 0.9420 / 0.9680 with F5Q 0.9005 and F4Q 0.9504
(Table 6); windows: joint 0.763 / 0.875 / 0.897 at W = 100 / 200 / 300 (200 / 400 / 600 ns),
per qubit F5Q 0.762 at W = 100 and 0.892 at W = 300. Each design retrains in about 13 minutes on
one GPU. The whole flow for each experiment:

```bash
QK_DEVICES=0,1,2,3,4,5 scripts/run_flow.sh configs/mit_joint.env        # 1.1–2.5 h on six GPUs
QK_DEVICES=0,1,2,3,4,5 scripts/run_flow.sh configs/mit_per_qubit.env    # five searches, 12–36 min each
```

Expected: designs of the same family as the shipped ones (Table 8) at fidelities within about 0.001
of the paper's; as in E3b, the search may select a neighbouring design.

## 7. Notes for evaluators

* **Synthetic simulation vectors for the MIT designs.** The MIT traces cannot be redistributed, so
  each MIT design ships 200 synthetic traces instead of real ones: a random level per filter window
  and quadrature, scaled to spread the KAN's input codes over their range, plus noise
  (`tools/tree_golden.py --synthesize`). The expected decisions come from the bit-exact integer
  model, which `tools/tree_golden.py --check` rebuilds from the tree. When the designs were emitted,
  the same gates also passed on 200 real validation shots, and `scripts/retrain_design.sh` re-emits
  any design with real shots once the data is available.
* **Tolerances.** Retraining repeats the paper's seeds, but GPU training is not bitwise
  deterministic, so per-seed fidelities can differ in the fourth decimal. A re-emitted design has the
  same structure, cycles and DSPs, but its table contents, and so its LUT count, can differ slightly
  from the shipped design.
* **KANELÉ's own build scripts.** `designs/*/kan/firmware/vivado/*.tcl` are generated by KANELÉ and
  name its default part; the paper's implementation uses `vivado/build_bundle.py` instead.
* **Configuration.** All paths and devices are environment variables (`README.md`, Configuration).

## 8. Reuse

* **Another dataset or qubit count.** Write a cache in the layout that
  `tools/build_fermilab_cache.py` produces (`X_{train,test}_q<k>.npy`: integer I/Q traces of
  qubit k, shape (shots, samples, 2); `y_{train,test}_joint_q<layout>.npy`: joint state labels),
  then add a track to `track_env` in `scripts/env.sh` that sets `DE_MQ_LAYOUT` (the qubits, in
  order) and the cache paths; the three existing tracks are the template.
* **Another FPGA or clock.** The cost models are the measured fits in `fits/final_area_v12f.json`,
  read by `kanele_core.py`; refitting them to post-route results on another part, and passing
  `--part` / `--clock` to `vivado/build_bundle.py`, retargets the flow.
* **Integration.** Each design's integration tops and their interface are described in `README.md`
  (RTL interface); `tools/tree_golden.py` gives the expected decision for any input trace.
