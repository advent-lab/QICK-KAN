# The paper's seven headline designs

Each folder is one design as `rtl/emit_mq_design.py` emitted it from the seed-777 model; each is bit-exact in simulation against the trained model (`scripts/check_designs.sh`).

| file | contents |
|---|---|
| `top/top_readout_mq_axi.sv` | integration top: one `32·NQ`-bit word per sample, window gate, the whole chain (the synthesized top) |
| `top/top_readout_mq_gated.sv` | integration top: one 32-bit stream per qubit, window gate |
| `top/top_readout_mq.sv`, `top/argmax_*.sv`, `top/kan_flat.vhd` | the chain without the gate: matched filters → KAN → argmax |
| `preproc/pp_q<k>_mf.sv`, `pp_q<k>_mf_weights.mem` | folded matched filter of qubit k and its weight ROM |
| `kan/firmware/src/*.vhd`, `kan/firmware/mem/*.mem` | the KAN core (KANELE), one ROM per active edge |
| `kan/truth_tables.json` | every edge's quantized function (input code → output) |
| `sim/golden_vectors.npz`, `kan/firmware/sim/vectors_*.txt` | 200 input traces with their expected codes, KAN outputs and decisions |
| `manifest.json` | the emitter's record: window, matched-filter and fold constants, KAN shape, latency |
| `prediction.json` | the cost model's prediction for this design (area, period, cycles), written before implementation |
| `design.json` | the design vector (to retrain it: `scripts/retrain_design.sh <name>`), its test fidelity and post-route result |

The MIT designs' simulation vectors are synthetic, since the MIT traces cannot be redistributed; the Fermilab designs' are real validation shots. `tools/tree_golden.py <design> --check` recomputes the expected values from the design's own files.

Window is `[t0, W)` in samples (MIT: 2 ns per sample; Fermilab: one sample about every 3.25 ns). Test fidelity is the mean ± standard deviation over five seeds on the full test split (five-qubit designs: F5Q, the geometric mean over qubits). Hardware is post-route, Vivado 2022.2, `xczu49dr-ffvf1760-2-e`, out of context at a 3.0 ns constraint, with the window gate included; a design meets QICK's 307.2 MHz clock if its period is ≤ 3.255 ns. None uses BRAM.

| design | experiment | window | KAN | cycles (ns at 307.2 MHz) | test F | LUT + DSP | period (ns) |
|---|---|---|---|---|---|---|---|
| `mit_5q` | MIT 5 Qubit | [0, 500) | 24–12–32 | 7 (22.8) | 0.9076 ± 0.00007 | 8,077 + 10 | 3.130 |
| `mit_1q_q1` | MIT Single Qubit (Q1) | [0, 500) | 4–8–2 | 5 (16.3) | 0.9681 ± 0.00014 | 902 + 2 | 2.795 |
| `mit_1q_q2` | MIT Single Qubit (Q2) | [0, 500) | 10–8–2 | 6 (19.5) | 0.7256 ± 0.00017 | 1,349 + 2 | 2.770 |
| `mit_1q_q3` | MIT Single Qubit (Q3) | [0, 500) | 10–8–2 | 6 (19.5) | 0.9243 ± 0.00015 | 1,153 + 2 | 2.742 |
| `mit_1q_q4` | MIT Single Qubit (Q4) | [50, 500) | 10–8–2 | 6 (19.5) | 0.9420 ± 0.00006 | 1,305 + 2 | 2.714 |
| `mit_1q_q5` | MIT Single Qubit (Q5) | [0, 500) | 4–8–2 | 5 (16.3) | 0.9680 ± 0.00002 | 800 + 2 | 2.611 |
| `fermilab_1q` | Fermilab Single Qubit | [50, 500) | 4–8–2 | 5 (16.3) | 0.9616 ± 0.00003 | 678 + 2 | 2.672 |

The paper's shorter-window results retrain these same designs at a shorter window (`scripts/retrain_design.sh <design> <W>`); they are reported as fidelity only, so no RTL is shipped for them.
