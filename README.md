# QICK-KAN: Matched Filter + Quantized KAN Qubit Readout for FPGAs

QICK-KAN builds FPGA qubit-state discriminators: a matched filter per qubit feeding a quantized
Kolmogorov-Arnold network ([KANELE](https://github.com/Duchstf/KANELE)). A differential-evolution
search picks the design (acquisition window, filter windows, KAN size and bit-widths) by trading
validation fidelity against area and latency predicted by a cost model fitted to Vivado results.
The winning design is retrained, scored on the test set, emitted as SystemVerilog/VHDL, verified
bit-exactly in simulation, and implemented in Vivado.

Datasets: the Fermilab QICK single-qubit dataset, and the Lienhard et al. five-qubit multiplexed
dataset (all five qubits jointly, or one qubit at a time).

The RTL of the paper's seven headline designs is in [`designs/`](designs/README.md). Artifact evaluators
start with [`ARTIFACT_EVALUATION.md`](ARTIFACT_EVALUATION.md).

## Setup

Linux, Python 3.10, GHDL 4.1.0, and Vivado (the cost model was fitted on Vivado 2022.2,
part `xczu49dr-ffvf1760-2-e`).

```bash
conda env create -f environment.yml       # qick-kan: search, training, RTL emission
conda env create -f environment-sim.yml   # qick-kan-sim: Verilator 4.228 + pyverilator
```

pyverilator 0.7.0 needs a one-line patch for Verilator 4.228: in
`site-packages/pyverilator/pyverilator.py` (function `search_for_signal_decl`), replace
`signal_name = result.group(2)` with `signal_name = result.group(2).lstrip('&')`.

Every command below runs from the repository root in this shell:

```bash
conda activate qick-kan
SIM=$(conda info --base)/envs/qick-kan-sim
export QK_HDL_PYTHON=$SIM/bin/python PATH=$PATH:$SIM/bin GHDL=/path/to/ghdl
source /path/to/Xilinx/Vivado/2022.2/settings64.sh
```

## Data

The Fermilab data ([Zenodo 10.5281/zenodo.14427490](https://doi.org/10.5281/zenodo.14427490),
B. Du, CC-BY-4.0) is downloaded and cached in one step (12.3 GB download, ~6 GB cache):

```bash
python tools/build_fermilab_cache.py --download
```

The Lienhard raw files are not public yet; they are available from Lienhard et al. on request. With `DRaw_C_Tr_v0.hdf5` and `DRaw_C_Te_v0.hdf5` in
`data/raw/lienhard/`, build its cache (~31 GB) with:

```bash
python tools/build_lienhard_cache.py
```

## Run

One command runs every step below for one of the paper's experiments, from a config that sets the
dataset, the FPGA part and clock, the area and latency targets, the objective weights and the
search budget (`configs/`; `configs/custom.env` is the template for a new dataset):

```bash
QK_DEVICES=0,1,2,3 scripts/run_flow.sh configs/fermilab_single_qubit.env   # or mit_joint.env, mit_per_qubit.env; --vivado to implement
QK_DEVICES=cpu scripts/run_flow.sh configs/fermilab_single_qubit.env --smoke   # about 8 minutes on CPU, checks that every step runs
```

The steps one at a time: `TRACK` is `fermilab`, `lienhard` (five qubits) or `lienhard_q1` … `lienhard_q5`; `777` is the
search seed. `QK_DEVICES` lists GPU ids (default `0`) or `cpu`.

```bash
QK_DEVICES=0,1,2,3 scripts/search.sh fermilab 777 12   # 1. DE search, 12 parallel evaluations
scripts/stage2.sh fermilab 777                         # 2. retrain the 10 best at full budget
scripts/retrain.sh fermilab 777                        # 3. retrain the winner with 5 seeds
scripts/evaluate.sh fermilab 777                       # 4. test-set fidelity
scripts/emit_and_verify.sh runs/ckpt/fermilab_s777/winner_s777.pt runs/rtl/fermilab_s777   # 5. RTL (--sim: + simulation)
```

The search takes ~20 min for one qubit and ~1 h for five on 4–6 GPUs. Step 5 emits the RTL,
scores it on the validation split and writes the cost model's prediction (`prediction.json`); with
`--sim` it also simulates the RTL bit-exactly against the model (GHDL and Verilator, the
`qick-kan-sim` environment).

Implement the design in Vivado (`--sim` simulates each design again on exactly the packed files):

```bash
python vivado/build_bundle.py runs/rtl/fermilab_s777 --out runs/vivado/fermilab_s777 --no_tar
python vivado/run_campaign.py --root runs/vivado/fermilab_s777 --jobs 4
python rtl/collect_sweep_results.py runs/vivado/fermilab_s777/CHAINS
```

Results (LUT, FF, DSP, WNS) go to `runs/vivado/fermilab_s777/CHAINS/results.csv`; the cost
model's predictions are in `runs/vivado/fermilab_s777/PREDICTIONS.csv`. The design meets QICK's
307.2 MHz clock when `achievable_clk_ns` ≤ 3.255.

Window study, with a window end W in samples (default 500):

```bash
scripts/search.sh lienhard 777 12 200     # re-search at W = 200, then:
scripts/stage2.sh lienhard 777 10 200
scripts/retrain.sh lienhard 777 200
scripts/evaluate.sh lienhard 777 200
scripts/genes.sh lienhard 777 200         # or: retrain the W = 500 winner at W = 200
scripts/evaluate.sh lienhard 777 200 genes
```

## Shipped designs

`designs/<name>/` holds each headline design's RTL, memory files, manifest, cost-model prediction,
design vector and simulation vectors (table in [`designs/README.md`](designs/README.md)). Without a
GPU, a dataset or Vivado:

```bash
scripts/check_designs.sh                     # bit-exact checks of every shipped design (GHDL + Verilator)
```

With Vivado, implement them all and compare with each design's `prediction.json`:

```bash
D=$(ls -d designs/*/ | xargs -n1 basename)
python vivado/build_bundle.py $(printf 'designs/%s ' $D) --names $D --out runs/vivado/designs --no_tar
python vivado/run_campaign.py --root runs/vivado/designs --jobs 7
python tools/compare_predictions.py runs/vivado/designs
```

With the dataset, retrain any of them from its design vector (five seeds, test scores, RTL):

```bash
scripts/retrain_design.sh fermilab_1q          # add a window end W (e.g. 300) to retrain it at a shorter window
```

## RTL interface

Each emitted design (`runs/rtl/<name>/top/`) has two integration tops. Both take whole readout
traces, keep only the trained window, and raise `state_valid` a fixed number of cycles
(`decision_latency_cycles` in `manifest.json`) after the last window sample.

* `top_readout_mq_axi`: one `32·NQ`-bit word per sample; word k is qubit `layout[k]`, with
  I = `[13:0]` and Q = `[31:18]`.
* `top_readout_mq_gated`: one 32-bit stream per qubit (`s_axis_tdata_<q>`); streams may be skewed.

`TRACE_LEN` (parameter) is the number of samples per shot when traces arrive back to back
(default: Fermilab 770, Lienhard 1000). With `TRACE_LEN = 0`, each shot starts at `shot_start`;
tie `shot_start` to 0 if unused. Bit k of `state` is qubit `layout[k]`.

## Configuration

| variable | default | meaning |
|---|---|---|
| `QK_DATA_ROOT` | `data/` | raw data and caches |
| `QK_RUN_ROOT` | `runs/` | searches, checkpoints, RTL, Vivado runs |
| `QK_FERMILAB_CACHE`, `QK_LIENHARD_CACHE` | `$QK_DATA_ROOT/fermilab`, `.../lienhard` | dataset caches |
| `QK_DEVICES` | `0` | GPU ids or `cpu` |
| `QK_NO_RMF` | `1` | `0` adds the RMF filter option to the search |
| `QK_PART`, `QK_CLOCK_NS`, `QK_COST_FIT`, `QK_MAX_LUT` | `xczu49dr-ffvf1760-2-e`, `3.255`, `fits/final_area_v12f.json`, `50000` | target part and clock, the cost models fitted on that part, largest accepted pipeline |
| `QK_WEIGHTS`, `QK_AREA_NORM`, `QK_LATENCY_TARGET_NS` | `0.8,0.1,0.1`, `25000`, 24 (one qubit) / 32 | search objective: weights on fidelity, area, latency and their normalizations |
| `QK_POP`, `QK_GENS`, `QK_DE_EPOCHS`, `QK_DE_SUBSAMPLE`, `QK_STAGE2_K`, `QK_EPOCHS`, `QK_SEEDS` | 40, 40, 12, 150000, 10, 25, 777–781 | search and retraining budget |

`configs/common.env` sets all of these to the paper's values (`ARTIFACT_EVALUATION.md`, Section 4).

## License

QICK-KAN is released under the MIT license ([`LICENSE`](LICENSE)); this covers the code and the
RTL in `designs/`. To cite it, see [`CITATION.cff`](CITATION.cff).
`third_party/kanele/` is an unmodified copy of KANELE (commit `9b9621f`) under its MIT license;
`quant.py` also carries an Apache-2.0 header (from Xilinx LogicNets / NeuraLUT).
