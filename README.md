# QICK-KAN: Matched Filter + Quantized KAN Qubit Readout for FPGAs

This repository implements the QICK-KAN (KANELE-Q) design flow: a superconducting-qubit
state discriminator for FPGAs composed of a per-qubit matched filter (MF) front end whose
output is quantized directly into the codes of a quantized Kolmogorov-Arnold network
(KAN) classifier ([KANELE](https://github.com/Duchstf/KANELE): each spline edge is one
LUT ROM). The architecture (window start, filter window count, pre-shift, KAN layer widths,
bit-widths, grid size, spline order) is optimized via differential evolution (DE)
guided by an objective combining validation fidelity with a cost model fitted to
Vivado out-of-context implementation measurements. Winning designs are retrained, evaluated
on the test split, emitted as SystemVerilog and VHDL, verified in simulation, priced, and
packaged for Vivado implementation. Emitted top modules process full readout traces
and crop the active window using an internal window gate preceding the matched filters.

```
raw data ──► caches ──► stage-1 DE search ──► stage-2 re-evaluation ──► 5-seed retrains
   (tools/build_*_cache.py)  (de_kanele_multiqubit.py)  (tools/stage2_reeval.py)  (tools/train_ckpt.py)
                                                                                     │
  Vivado OOC bundle ◄── pricing ◄── GHDL + L2 stream ladder ◄── RTL emission ◄── test evaluation
 (vivado/build_bundle.py) (tools/price_tree.py) (rtl/sim/...)  (rtl/emit_mq_design.py) (tools/eval_test.py)
```

Two datasets are supported: the Lienhard et al. five-qubit frequency-multiplexed
readout dataset (5 concurrent qubits, 32 joint classes, or individual single qubits), and the
Fermilab QICK single-qubit dataset.

## License

* `third_party/kanele/`: vendored copy of KANELE modules
  (`KANQuant.py`, `quant.py`, `KAN_LUT.py`, `templates/`) from
  https://github.com/Duchstf/KANELE at commit `9b9621f`, unmodified, under its MIT
  license (`third_party/kanele/LICENSE`). `quant.py` additionally carries an Apache-2.0
  header (derived from Xilinx LogicNets / NeuraLUT).

## Repository layout

| path | what |
|---|---|
| `qk_config.py` | all file-system locations (environment variables, see below) |
| `de_kanele_multiqubit.py` | stage-1 DE search (any qubit layout); its evaluation path is reused by every later step |
| `de_helpers.py`, `de_common.py` | DE operators, YAML logging, GPU-child cleanup; manifests, checkpointing, splits |
| `kanele_core.py` | the search objective `compute_cost`, the measured cost model `measured_predictors()`, the exact MF fold shared with the emitter |
| `fits/final_area_v12f.json` | coefficients of the final hardware predictors |
| `kanele_preproc/` | MF / RMF templates and the bit-exact integer feature extractors |
| `train_kanele.py`, `multiqubit.py` | KAN training bridge, threshold export; joint-label conventions and fidelity |
| `tools/` | data builders, stage 2, retraining, test evaluation, pricing |
| `rtl/` | RTL emitter, RTL templates, golden models, chain packer, report collector |
| `rtl/sim/` | GHDL KAN-core gate, pyverilator L2 stream ladder |
| `vivado/` | OOC bundle builder and resumable Vivado runner |
| `scripts/` | the production recipe as shell scripts |
| `third_party/kanele/` | KANELE sources (see License) |

## Requirements

* Linux, Python 3.10.
* **Training environment** (search, retraining, evaluation, emission, pricing):
  `environment.yml` / `requirements.txt`: numpy 1.26.4, torch 2.8.0 (CUDA 12.6 build),
  brevitas 0.12.1, joblib 1.6.0, PyYAML 6.0.3, h5py 3.16.0 (Lienhard cache builder),
  scipy 1.15.3 (only `tools/stats_ci.py` exact intervals / McNemar).
* **Simulation environment** (L2 stream ladder): `environment-sim.yml`: Verilator
  **4.228** (Verilator 5 breaks pyverilator), conda `cxx-compiler`, numpy, pyverilator
  0.7.0 with a one-line patch: in `site-packages/pyverilator/pyverilator.py`, function
  `search_for_signal_decl`, change `signal_name = result.group(2)` to
  `signal_name = result.group(2).lstrip('&')` (Verilator >= 4.21 declares ports as
  `VL_IN8(&clk, ...)`). The `verilator` binary must be on `PATH`.
* **GHDL 4.1.0** (mcode backend; the release binary works) for the KAN-core gate.
* **Vivado** only for implementation of the bundle (the cost model was fitted on
  Vivado 2022.2 results, part `xczu49dr-ffvf1760-2-e`).

```bash
conda env create -f environment.yml          # -> qick-kan
conda env create -f environment-sim.yml      # -> qick-kan-sim, then apply the pyverilator patch
```

## Configuration

| variable | default | meaning |
|---|---|---|
| `QK_DATA_ROOT` | `<repo>/data` | dataset root |
| `QK_RUN_ROOT` | `<repo>/runs` | searches, checkpoints, RTL trees, bundles |
| `QK_LIENHARD_CACHE` | `$QK_DATA_ROOT/lienhard` | Lienhard demodulated cache (X and labels) |
| `QK_FERMILAB_CACHE` | `$QK_DATA_ROOT/fermilab` | Fermilab cache |
| `KANELE_SRC` | `<repo>/third_party/kanele/src` | KANELE sources |
| `DE_MQ_LAYOUT` | `5 4 3 2 1` | qubits classified (`1` = Fermilab qubit or Lienhard Q1; set caches explicitly) |
| `DE_MQ_DEMOD_CACHE`, `DE_MQ_LABEL_CACHE` | Lienhard cache | cache directories the search reads |
| `DE_MQ_WINDOW_END` | `500` | acquisition window (samples, 2 ns each) |
| `DE_MQ_COST_MODEL` | `measured` | `measured` = production objective; `legacy` = earlier analytic objective |
| `DE_MQ_NO_RMF` | `0` (scripts: `1`) | `1` removes the RMF option from the search space (the current designs use no RMF) |
| `KANELE_BATCH`, `KANELE_LR`, `KANELE_GPU_LOOP` | 512, 1e-3, 0 | stage-1 training recipe (the scripts set 8192 / 0.004 / 1 for stage 1 only) |
| `KANELE_EVAL_CHUNK` | `8192` | evaluation batch (lower on a shared GPU) |
| `KANELE_NO_GPU_CLEANUP` | `0` | `1` = never kill child processes on exit/signal |
| `QK_DEVICES` (scripts) | `0` | GPU ids, comma-separated, or `cpu` |
| `QK_NO_RMF` (scripts) | `1` | `0` puts the RMF option back into the search (runs get the suffix `_rmf`) |
| `QK_PYTHON`, `QK_HDL_PYTHON`, `GHDL` (scripts) | `python`, `$QK_PYTHON`, `ghdl` | interpreters / simulator |

Every Python entry point also accepts devices explicitly: the search and stage 2 take
`--devices cpu|0,1,...`; `train_ckpt.py` and `eval_test.py` take `--device cpu|cuda|cuda:N`;
emission and pricing always run on CPU. Each stage is importable as well
(`de_kanele_multiqubit.main(argv)`, `stage2_reeval.run(...)`, `train_ckpt.train_one(...)`,
`eval_test.run(...)`, `eval_seeds.run(...)`, `emit_mq_design.main(argv)`,
`price_tree.price(...)`, `pack_mq_chain_handoff.pack(...)`, `build_bundle.build(...)`,
`build_lienhard_cache.build(...)`, `build_fermilab_cache.build(...)`). The search module
binds its layout, caches and cost model when it is **imported**, so set the `DE_MQ_*`
variables before importing it and use one process per layout/dataset. Importing it also
installs SIGINT/SIGTERM handlers that kill the process's child processes (loky workers)
unless `KANELE_NO_GPU_CLEANUP=1`.

## Data layout

Raw inputs (not included):

* Fermilab: Zenodo [10.5281/zenodo.14427490](https://doi.org/10.5281/zenodo.14427490)
  (B. Du, CC-BY-4.0). `tools/build_fermilab_cache.py --download` fetches the two arrays
  below (12.3 GB) and checks their md5.
* Lienhard: the raw HDF5 files are not publicly available yet; with them in place,
  `tools/build_lienhard_cache.py` builds the cache.

```
$QK_DATA_ROOT/raw/lienhard/DRaw_C_Tr_v0.hdf5   X_train (480000, 1000, 2) float64 I/Q, y_train (480000,) int32
$QK_DATA_ROOT/raw/lienhard/DRaw_C_Te_v0.hdf5   X_test (1120000, 1000, 2), y_test (1120000,)
        raw label: bit (q-1) of y is qubit q's outcome
$QK_DATA_ROOT/raw/fermilab/0528_X_train_0_770.npy   (90, 2, 5000, 770, 2)  (sample, state, shot, time, I/Q)
$QK_DATA_ROOT/raw/fermilab/0528_X_test_0_770.npy    (10, 2, 5000, 770, 2)
```

Caches written by the builders and read by everything else:

```
<cache>/X_{train,test}_q<q>.npy          (N, T, 2) int32 per qubit stream (Lienhard T = 500, Fermilab T = 750)
<cache>/y_{train,test}_joint_<tag>.npy   (N,) int32; tag = q5q4q3q2q1 (bit k = qubit [5,4,3,2,1][k]) or q<q>
```

Lienhard streams are demodulated at the stated intermediate frequencies (Q1 +65, Q2 +26,
Q3 −24, Q4 −70, Q5 −127 MHz in the dataset's sign convention), ×64, clipped to 14 bits.

The search splits train into fit / validation (15 %, seed 1234); MF templates, fold
calibration and training use the fit split only; the test split is read only by
`tools/eval_test.py` (and by the emitter only if asked: `--verify_split test`).

## Step by step

Commands assume the repository root as working directory and the training environment
active; `scripts/*.sh` wrap the production recipe (they source `scripts/env.sh`).

1. **Caches** (minutes each; ~6 GB for Fermilab, ~31 GB for Lienhard):
   ```bash
   python tools/build_fermilab_cache.py --download   # Zenodo download, md5 check, cache
   python tools/build_lienhard_cache.py              # needs the raw HDF5 files; stated IFs
   ```
2. **Stage 1: DE search** (population 40 x 40 generations, weights 0.8/0.1/0.1 on
   fidelity/area/latency, 12 epochs on 150 000 fit shots per candidate, batch 8192,
   LR 0.004). Execution time: 15-20 min (one qubit) to ~1 h (five qubits) on GPUs
   with 12-24 parallel evaluations; CPU-only runs are supported.
   ```bash
   QK_DEVICES=0,1,2,3 scripts/search.sh lienhard 777 12        # TRACK = lienhard | lienhard_q1..q5 | fermilab
   QK_DEVICES=0,1 scripts/search.sh fermilab 777 8
   ```
   The RMF option is disabled (`QK_NO_RMF=1`, default). An optional fourth argument sets the
   window end W in samples (default 500), e.g. `scripts/search.sh lienhard 777 12 200`;
   subsequent steps take the same W (runs get suffix `_w<W>`).
   Output: `$QK_RUN_ROOT/searches/<EXP>/<timestamp>/` with `manifest.json`,
   `de_log.yaml`, `checkpoint.pkl` (resumable with `--resume`), `best_config.json`.
3. **Stage 2: Full-budget re-evaluation**: Top 10 distinct designs of the final population retrained at full
   budget (25 epochs, all fit shots, batch 512, LR 1e-3); lowest full-budget cost wins
   (~5 min on GPUs): `scripts/stage2.sh lienhard 777 [JOBS] [W]` -> `stage2.json`.
4. **Retrain**: Train the stage-2 winner with seeds 777-781 (25 epochs; 3-7 min per seed on a
   GPU): `scripts/retrain.sh lienhard 777 [W]` -> `$QK_RUN_ROOT/ckpt/<EXP>/winner_s77*.pt`.
   Window study: `scripts/genes.sh lienhard 777 W` retrains the W = 500
   design's genes at window end W -> `ckpt/<EXP>_genes_w<W>/`.
5. **Test evaluation** (single forward pass on CPU, ~20 s to 2 min per checkpoint):
   `scripts/evaluate.sh lienhard 777 [W [genes]]` -> per-seed `*_test.json` + `test_summary.json`.
   Single checkpoint: `python tools/eval_test.py --ckpt CKPT.pt [--preds]`. Rejects
   checkpoints whose recorded cache / window / template does not
   match this environment.
6. **RTL emission and verification** (CPU, ~2-8 min per design):
   ```bash
   QK_HDL_PYTHON=/path/to/qick-kan-sim/bin/python GHDL=/path/to/ghdl \
     scripts/emit_and_verify.sh $QK_RUN_ROOT/ckpt/<EXP>/winner_s777.pt $QK_RUN_ROOT/rtl/<EXP>_s777
   ```
   Runs `rtl/emit_mq_design.py` (bit-exact checks on every validation shot: folded MF
   codes vs. threshold table, KAN ROM tables vs. model, priced == built cycles and
   features), the GHDL KAN-core gate (function + exact streaming latency), the
   L2 stream ladder (every matched filter gapless/gapped, the full top with aligned /
   gapped / skewed concurrent streams, exact decision latency, and both window-gated
   tops with whole traces, framed by count and by `shot_start`, plus a negative
   control), and `tools/price_tree.py` (predicted LUT/DSP, timing, cycles).
   Window gate unit test: `python rtl/sim/test_win_gate_pyverilator.py` (simulation environment).
7. **Vivado bundle** (runs all three gates on packed files; synthesized top is
   the gated `top_readout_mq_axi`, with `s_axis_tvalid` / `shot_start` timed;
   predicted LUTs = chain prediction + 21 LUT for window gate):
   ```bash
   QK_HDL_PYTHON=... GHDL=... python vivado/build_bundle.py TREE [TREE ...] --out $QK_RUN_ROOT/bundles/b1
   ```
   Then on a Vivado machine: `python3 run_campaign.py --root . --jobs 4` and
   `python3 collect_sweep_results.py CHAINS --out results.csv`.

## RTL interface

Each tree has two integration tops (in `top/`); both cut the trained window
`[sig_start, sig_start + window_samples)` (recorded in `manifest.json`, `window_gate`) out of
each shot without adding cycles: `state` / `state_valid` assert `decision_latency_cycles` after the
last window sample.

* `top_readout_mq_axi`: one `32*NQ`-bit word per sample, word k = qubit `layout[k]`, each
  word I = `[13:0]`, Q = `[31:18]`; one `s_axis_tvalid` / `s_axis_tready`.
* `top_readout_mq_gated`: one 32-bit stream per qubit (`s_axis_tdata_<q>`, ...); streams may be
  skewed or gapped, each has its own gate.

Framing: `TRACE_LEN` (parameter, default the dataset's recorded trace: Fermilab 770,
Lienhard 1000; `--trace_len` at emission) = samples per shot when whole traces arrive back
to back; with `TRACE_LEN = 0` a shot starts at `shot_start` (the beat in that cycle, or the
next one, is sample 0). Tie `shot_start` to 0 if unused. `state` bit k = qubit `layout[k]`.
`top_readout_mq` (no gate) expects exactly the window samples.
