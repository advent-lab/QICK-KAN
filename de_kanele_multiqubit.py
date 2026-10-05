"""Concurrent multi-qubit KAN differential evolution search (stage 1)."""

import os
import sys
import math
import time
import json
import random
import argparse
import multiprocessing

import numpy as np
import torch
from joblib import Parallel, delayed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Shared machinery: GPU cleanup + signal handlers (registered on import),
# YAML logging, DE operators, extractors and predictors.
import de_helpers as base
from de_helpers import (
    gpu_cleanup, _safe_serialize, make_yaml_entry, append_yaml_entry,
    compute_weights, compute_rmf_weights,
    extract_features_mf,
    predict_resources_dp,
    predict_resources_kan, _KAN_LUT_MODELS,
    _midpoint_repair, de_crossover, lehmer_mean, arithmetic_mean, RunLedger,
)
from multiqubit import (extract_qubit_labels_multi, pack_compact_joint,
                        joint_to_per_qubit, per_qubit_fidelity_from_joint)
import de_common
import qk_config

try:
    from train_kanele import (train_kanele_and_return_fidelity_multi_qubit,
                              input_affine_codes, model_truth_tables_fast)
except BaseException as _e:
    print(f"[WARN] train_kanele multiqubit import failed ({_e}). Using dummy.")
    input_affine_codes = None
    model_truth_tables_fast = None
    def train_kanele_and_return_fidelity_multi_qubit(cfg, train_data, test_data,
                                                     *, n_qubits, layout_order=None,
                                                     device=None, epochs=None,
                                                     verbose=False, return_model=False):
        F = int(train_data[0].shape[1])
        hidden = cfg.get("hidden_layers") or [int(cfg.get("hidden1", 16))]
        layers = [F] + [int(h) for h in hidden if h] + [1 << n_qubits]
        bw = [int(cfg.get("input_bitwidth", 8))] + \
             [int(cfg.get("hidden_bitwidth", 6))] * (len(layers) - 1)
        stats = {"active_edges": [layers[i] * layers[i+1] for i in range(len(layers)-1)],
                 "total_edges": [layers[i] * layers[i+1] for i in range(len(layers)-1)],
                 "remaining_fraction": 1.0, "layers": layers, "layers_bitwidth": bw,
                 "grid_size": int(cfg.get("grid_size", 6)),
                 "spline_order": int(cfg.get("spline_order", 3)),
                 "joint_accuracy": 0.0}
        lo = layout_order or list(range(n_qubits, 0, -1))
        per_q = {int(q): 0.8 for q in lo}
        return (0.8, per_q, stats, None) if return_model else (0.8, per_q, stats)

# -----------------------
# Layout / DE vector constants
# -----------------------
QUBIT_LAYOUT_ORDER = [int(q) for q in os.environ.get("DE_MQ_LAYOUT", "5 4 3 2 1").split()]
N_QUBITS = len(QUBIT_LAYOUT_ORDER)
LAYOUT_TAG = "".join(f"q{q}" for q in QUBIT_LAYOUT_ORDER)

OFF_NUM_FILTER = 0 * N_QUBITS
OFF_PRE_SHIFT = 1 * N_QUBITS
OFF_USE_RMF = 2 * N_QUBITS
_G = 3 * N_QUBITS
IDX_SIG_START = _G + 0
IDX_SIG_LEN = _G + 1
IDX_H1 = _G + 2
IDX_H2_EXISTS = _G + 3
IDX_H2 = _G + 4
IDX_IN_BITS = _G + 5
IDX_HID_BITS = _G + 6
IDX_GRID = _G + 7
IDX_ORDER = _G + 8
VECTOR_LEN = _G + 9

def i_num_filter(k): return OFF_NUM_FILTER + k
def i_pre_shift(k): return OFF_PRE_SHIFT + k
def i_use_rmf(k): return OFF_USE_RMF + k

SIG_START_RANGE = [0, 50, 100]
PRE_SHIFT_RANGE = list(range(2, 10))
NUM_FILTER_CAP = 5
H_STEP = 4
H1_RANGE = (8, 64)
H2_RANGE = (8, 32)                 # width only; existence is IDX_H2_EXISTS
INPUT_BITS_RANGE = [6, 7, 8]
HIDDEN_BITS_RANGE = [4, 5, 6, 7, 8]
GRID_SIZE_RANGE = [4, 6, 8, 10]
SPLINE_ORDER_RANGE = [2, 3, 4]
OUTPUT_BITS = 6                    # fixed
PRUNE_THRESHOLD = 0.05

# -----------------------
# Run-mode globals (set by main; env-mirrored for loky workers)
# -----------------------
WINDOW_END = int(os.environ.get("DE_MQ_WINDOW_END", "500"))
DEMOD_CACHE = os.environ.get("DE_MQ_DEMOD_CACHE", qk_config.LIENHARD_CACHE)
LABEL_CACHE = os.environ.get("DE_MQ_LABEL_CACHE", qk_config.LIENHARD_CACHE)
DE_EPOCHS = int(os.environ.get("DE_MQ_EPOCHS", "12"))
# Encoding realization the cost prices: "folded" (the input quantizer folded
# into each matched filter) or "separate" (standalone affine encoder; legacy
# objective only).
REALIZATION = os.environ.get("DE_MQ_REALIZATION", "folded")
# Which predictor set the objective uses:
#   "measured" — the Vivado-measured final-configuration predictors
#                (kanele_core.measured_predictors), the production objective;
#   "legacy"   — kept for compatibility. Recorded in the manifest; --resume refuses a
#                mismatch (resume needs a bit-identical cost).
COST_MODEL = os.environ.get("DE_MQ_COST_MODEL", "measured")
if COST_MODEL not in ("measured", "legacy"):
    raise SystemExit(f"DE_MQ_COST_MODEL must be measured|legacy, got {COST_MODEL!r}")
# Sample period for the logged effective latency (ns/sample).
T_S_NS = float(os.environ.get("DE_MQ_TS_NS", "2.0"))
# Per-generation top-10 logging (gen_top10_r* entries, so designs can be
# re-ranked post hoc). On by default.
LOG_TOP10 = os.environ.get("DE_MQ_LOG_TOP10", "1") == "1"
TRAIN_SUBSAMPLE = int(os.environ.get("DE_MQ_SUBSAMPLE", "0"))   # 0 = all fit rows
VAL_FRAC = float(os.environ.get("DE_MQ_VAL_FRAC", "0.15"))
# MF template: the diagonal inverse-variance template of
# kanele_preproc.compute_weights (recorded in manifests and checkpoints).
TEMPLATE_MODE = "diag"
if os.environ.get("DE_MQ_TEMPLATE", "diag") != "diag":
    raise SystemExit("DE_MQ_TEMPLATE: only the 'diag' matched-filter template is part of this flow")
# DE_MQ_NO_RMF=1 removes the RMF option from the search space (every use_rmf
# gene forced to 0 in decode/repair and initialization). Default off.
NO_RMF = os.environ.get("DE_MQ_NO_RMF", "0") == "1"
VAL_SEED = int(os.environ.get("DE_MQ_VAL_SEED", "1234"))

def _valid_sig_starts():
    vs = [s for s in SIG_START_RANGE if s < WINDOW_END]
    return vs or [0]

# -----------------------
# Worker globals
# -----------------------
GLOBAL_DATA_INITIALIZED = False
X_FIT_PERQ = None          # list[k] -> (N_fit, T, 2) int32, materialized
X_CAL_PERQ = None          # fold-calibration fit rows (kanele_core.fold_calibration_indices)
X_VAL_PERQ = None
X_FIT_SUB_PERQ = None      # pre-subsampled fit rows (TRAIN_SUBSAMPLE > 0):
Y_FIT_SUB = None           #   features are extracted on the training rows
                           #   only (bit-identical: same rows, extraction is
                           #   per-row independent).
Y_FIT_JOINT = None
Y_VAL_JOINT = None
Y_FIT_MULTI = None         # (N_fit, NQ) per-qubit bits (for MF weights)
GLOBAL_MF_I_PERQ = None
GLOBAL_MF_Q_PERQ = None
GLOBAL_RMF_I_PERQ = None
GLOBAL_RMF_Q_PERQ = None
WORKER_DEVICE = None


def data_paths():
    xs = [os.path.join(DEMOD_CACHE, f"X_train_q{q}.npy") for q in QUBIT_LAYOUT_ORDER]
    ys = [os.path.join(LABEL_CACHE, f"y_train_joint_{LAYOUT_TAG}.npy")]
    return xs, ys


def worker_init(n_gpus=1):
    """Load fit/val splits (materialized in RAM), compute MF/RMF weights from
    the FIT split only (no val leakage), pick a GPU round-robin."""
    global GLOBAL_DATA_INITIALIZED, X_FIT_PERQ, X_VAL_PERQ
    global Y_FIT_JOINT, Y_VAL_JOINT, Y_FIT_MULTI
    global GLOBAL_MF_I_PERQ, GLOBAL_MF_Q_PERQ, GLOBAL_RMF_I_PERQ, GLOBAL_RMF_Q_PERQ
    global WORKER_DEVICE

    if not GLOBAL_DATA_INITIALIZED:
        y_joint = np.load(os.path.join(LABEL_CACHE, f"y_train_joint_{LAYOUT_TAG}.npy"))
        n = len(y_joint)
        fit_idx, val_idx = de_common.train_val_indices(n, VAL_FRAC, VAL_SEED)

        X_FIT_PERQ, X_VAL_PERQ = [], []
        for q in QUBIT_LAYOUT_ORDER:
            x = np.load(os.path.join(DEMOD_CACHE, f"X_train_q{q}.npy"), mmap_mode="r")
            if x.shape[0] != n:
                raise ValueError(f"X_train_q{q} rows {x.shape[0]} != labels {n}")
            X_FIT_PERQ.append(np.ascontiguousarray(x[fit_idx]))
            X_VAL_PERQ.append(np.ascontiguousarray(x[val_idx]))
        Y_FIT_JOINT = y_joint[fit_idx].astype(np.int64)
        Y_VAL_JOINT = y_joint[val_idx].astype(np.int64)
        Y_FIT_MULTI = joint_to_per_qubit(Y_FIT_JOINT, QUBIT_LAYOUT_ORDER)

        GLOBAL_MF_I_PERQ, GLOBAL_MF_Q_PERQ = [], []
        GLOBAL_RMF_I_PERQ, GLOBAL_RMF_Q_PERQ = [], []
        for k in range(N_QUBITS):
            x_fit = X_FIT_PERQ[k]
            length = x_fit.shape[1]
            y_bin = Y_FIT_MULTI[:, k]
            wI, wQ = compute_weights(x_fit, y_bin, 0, length)
            rI, rQ = compute_rmf_weights(x_fit, y_bin, 0, length)
            GLOBAL_MF_I_PERQ.append(wI); GLOBAL_MF_Q_PERQ.append(wQ)
            GLOBAL_RMF_I_PERQ.append(rI); GLOBAL_RMF_Q_PERQ.append(rQ)

        # The fold-calibration shots (fit split, fixed seed): the same rows
        # the emitter scans S' on (kanele_core.fold_calibration_indices).
        global X_CAL_PERQ
        cal = _core.fold_calibration_indices(len(Y_FIT_JOINT))
        X_CAL_PERQ = [np.ascontiguousarray(x[cal]) for x in X_FIT_PERQ]

        # Pre-materialize the deterministic training subsample so per-eval
        # feature extraction runs on TRAIN_SUBSAMPLE rows, not all fit rows.
        # Same seed/domain as run_experiment's fallback path -> same rows.
        global X_FIT_SUB_PERQ, Y_FIT_SUB
        if TRAIN_SUBSAMPLE > 0 and len(Y_FIT_JOINT) > TRAIN_SUBSAMPLE:
            sub = de_common.subsample_indices(np.arange(len(Y_FIT_JOINT)),
                                              TRAIN_SUBSAMPLE, seed=VAL_SEED + 1)
            X_FIT_SUB_PERQ = [np.ascontiguousarray(x[sub]) for x in X_FIT_PERQ]
            Y_FIT_SUB = Y_FIT_JOINT[sub]

        GLOBAL_DATA_INITIALIZED = True

    if n_gpus > 0 and torch.cuda.is_available():
        actual = torch.cuda.device_count()
        try:
            proc = multiprocessing.current_process()
            wid = proc._identity[0] if getattr(proc, "_identity", None) else os.getpid()
            dev = torch.device(f"cuda:{wid % actual}")
            torch.cuda.set_device(dev)
            WORKER_DEVICE = dev
        except Exception as e:
            print(f"[WORKER pid={os.getpid()}] GPU assignment failed: {e}. CPU fallback.")
            WORKER_DEVICE = torch.device("cpu")
    else:
        WORKER_DEVICE = torch.device("cpu")


# -----------------------
# Helpers
# -----------------------
def feature_bitwidth_from_preproc(W_in, sig_length, num_filter, s_m, s_n, filt_type=1):
    """s_m = pre-shift, s_n = post-shift (W_in = 14-bit ADC)."""
    window_size = sig_length // max(1, num_filter)
    if filt_type == 1:
        max_val = int(window_size) * (2 ** max(0, W_in - int(s_m)) - 1)
    else:
        max_val = int(window_size) * (2 ** max(0, W_in - int(s_m)) - 1) * (2 ** max(0, s_n - 1))
    if max_val <= 0:
        return 1
    return max(1, int(max_val).bit_length() - int(s_n))


# ----------------------
# The objective is defined once, in kanele_core.py; re-exported here.
# ----------------------
import kanele_core as _core  # noqa: E402
from kanele_core import predict_resources_input_encoder  # noqa: E402,F401


# -----------------------
# DE encodings
# -----------------------
def _snap_step(val, lo, hi, step=H_STEP):
    v = int(round(val / step)) * step
    return int(np.clip(v, lo, hi))


def _divisors_leq(n, cap):
    return [i for i in range(1, min(cap, n) + 1) if n % i == 0] or [1]


def clamp_and_fix(vec, parent):
    v = vec.copy().astype(float)
    p = parent.copy().astype(float)

    # --- Global window genes first (per-qubit num_filter depends on them) ---
    v[IDX_SIG_START] = int(min(_valid_sig_starts(), key=lambda s: abs(s - v[IDX_SIG_START])))
    sig_len = max(1, WINDOW_END - int(v[IDX_SIG_START]))
    v[IDX_SIG_LEN] = sig_len
    divisors = _divisors_leq(sig_len, NUM_FILTER_CAP)

    # --- Per-qubit genes ---
    for k in range(N_QUBITS):
        v[i_num_filter(k)] = _midpoint_repair(v[i_num_filter(k)], p[i_num_filter(k)],
                                              1, max(divisors))
        v[i_num_filter(k)] = min(divisors, key=lambda d: abs(d - v[i_num_filter(k)]))

        v[i_pre_shift(k)] = _midpoint_repair(v[i_pre_shift(k)], p[i_pre_shift(k)],
                                             min(PRE_SHIFT_RANGE), max(PRE_SHIFT_RANGE))
        v[i_pre_shift(k)] = int(round(np.clip(v[i_pre_shift(k)],
                                              min(PRE_SHIFT_RANGE), max(PRE_SHIFT_RANGE))))

        v[i_use_rmf(k)] = 0 if (NO_RMF or round(v[i_use_rmf(k)]) <= 0) else 1

    # --- KAN globals ---
    v[IDX_H1] = _midpoint_repair(v[IDX_H1], p[IDX_H1], *H1_RANGE)
    v[IDX_H1] = _snap_step(v[IDX_H1], *H1_RANGE)

    v[IDX_H2_EXISTS] = 0 if round(v[IDX_H2_EXISTS]) <= 0 else 1
    v[IDX_H2] = _midpoint_repair(v[IDX_H2], p[IDX_H2], *H2_RANGE)
    v[IDX_H2] = _snap_step(v[IDX_H2], *H2_RANGE)

    for idx, rng in ((IDX_IN_BITS, INPUT_BITS_RANGE), (IDX_HID_BITS, HIDDEN_BITS_RANGE),
                     (IDX_GRID, GRID_SIZE_RANGE), (IDX_ORDER, SPLINE_ORDER_RANGE)):
        hi = len(rng) - 1
        v[idx] = _midpoint_repair(v[idx], p[idx], 0, hi)
        v[idx] = int(round(np.clip(v[idx], 0, hi)))

    for i in range(VECTOR_LEN):
        v[i] = int(v[i])
    return v


def decode_vector(vec):
    v = clamp_and_fix(vec, parent=vec)
    preproc = {
        "num_filter": [int(v[i_num_filter(k)]) for k in range(N_QUBITS)],
        "pre_shift": [int(v[i_pre_shift(k)]) for k in range(N_QUBITS)],
        "use_rmf": [int(v[i_use_rmf(k)]) for k in range(N_QUBITS)],
        "sig_start": int(v[IDX_SIG_START]),
        "sig_length": int(v[IDX_SIG_LEN]),
    }
    kan_cfg = {
        "hidden_layers": [int(v[IDX_H1])] + ([int(v[IDX_H2])] if int(v[IDX_H2_EXISTS]) else []),
        "input_bitwidth": INPUT_BITS_RANGE[int(v[IDX_IN_BITS])],
        "hidden_bitwidth": HIDDEN_BITS_RANGE[int(v[IDX_HID_BITS])],
        "output_bitwidth": OUTPUT_BITS,
        "grid_size": GRID_SIZE_RANGE[int(v[IDX_GRID])],
        "spline_order": SPLINE_ORDER_RANGE[int(v[IDX_ORDER])],
        "prune_threshold": PRUNE_THRESHOLD,
    }
    return preproc, kan_cfg


def random_individual():
    v = np.zeros(VECTOR_LEN, dtype=float)
    v[IDX_SIG_START] = random.choice(_valid_sig_starts())
    sig_len = max(1, WINDOW_END - int(v[IDX_SIG_START]))
    v[IDX_SIG_LEN] = sig_len
    divisors = _divisors_leq(sig_len, NUM_FILTER_CAP)
    for k in range(N_QUBITS):
        v[i_num_filter(k)] = random.choice(divisors)
        v[i_pre_shift(k)] = random.choice(PRE_SHIFT_RANGE)
        v[i_use_rmf(k)] = 0 if NO_RMF else random.choice([0, 1])
    v[IDX_H1] = _snap_step(random.randint(*H1_RANGE), *H1_RANGE)
    v[IDX_H2_EXISTS] = random.choice([0, 1])
    v[IDX_H2] = _snap_step(random.randint(*H2_RANGE), *H2_RANGE)
    v[IDX_IN_BITS] = random.randrange(len(INPUT_BITS_RANGE))
    v[IDX_HID_BITS] = random.randrange(len(HIDDEN_BITS_RANGE))
    v[IDX_GRID] = random.randrange(len(GRID_SIZE_RANGE))
    v[IDX_ORDER] = random.randrange(len(SPLINE_ORDER_RANGE))
    return clamp_and_fix(v, parent=v)


def de_mutation_current_to_pbest(x_i, x_pbest, x_r1, x_r2, F=0.7):
    """JADE current-to-pbest/1; all dims integer in this encoding."""
    mutant = x_i + F * (x_pbest - x_i) + F * (x_r1 - x_r2)
    for i in range(VECTOR_LEN):
        mutant[i] = round(mutant[i])
    return mutant


# -----------------------
# Experiment evaluation
# -----------------------
def _norm_mf_weights(k, rmf, start, flen):
    """Qubit k's MF (or RMF) weight vectors over the window, max-normalized
    jointly over I and Q — exactly what the extractor quantizes."""
    w_I = (GLOBAL_RMF_I_PERQ if rmf else GLOBAL_MF_I_PERQ)[k][start:start+flen].copy()
    w_Q = (GLOBAL_RMF_Q_PERQ if rmf else GLOBAL_MF_Q_PERQ)[k][start:start+flen].copy()
    mx = max(np.max(np.abs(w_I)), np.max(np.abs(w_Q)))
    if mx > 0:
        w_I /= mx; w_Q /= mx
    return w_I, w_Q


def extract_features_perq(X_perq, preproc):
    """Per-qubit MF (and RMF) features from raw int32 demod arrays -> concat.
    Weight vectors come from the fit-split precomputes (worker_init)."""
    start = preproc["sig_start"]
    flen = preproc["sig_length"]
    chunks = []
    dummy_y = None
    for k in range(N_QUBITS):
        X_q = X_perq[k]
        if dummy_y is None:
            dummy_y = np.zeros(len(X_q), dtype=np.int32)
        nf = preproc["num_filter"][k]
        s_m = preproc["pre_shift"][k]    # pre-shift
        s_n = 0                          # no post-shift
        use_rmf = bool(preproc["use_rmf"][k])

        if True:                          # matched filter only
            w_I, w_Q = _norm_mf_weights(k, False, start, flen)
            f_mf, _ = extract_features_mf(X_q, dummy_y, start, flen, w_I, w_Q, s_n, s_m, nf)
            if use_rmf:
                r_I, r_Q = _norm_mf_weights(k, True, start, flen)
                f_rmf, _ = extract_features_mf(X_q, dummy_y, start, flen, r_I, r_Q, s_n, s_m, nf)
                f_mf = np.concatenate([f_mf, f_rmf], axis=1)
        chunks.append(f_mf)
    return np.concatenate(chunks, axis=1)


def run_experiment(preproc, kan_config, debug=False, de_epochs=None, train_subsample=None):
    """de_epochs / train_subsample override the module-level DE budget when
    given (stage 2 reuses loky workers across budgets, so module globals
    would go stale)."""
    if not GLOBAL_DATA_INITIALIZED:
        worker_init()
    epochs = DE_EPOCHS if de_epochs is None else int(de_epochs)
    subsample = TRAIN_SUBSAMPLE if train_subsample is None else int(train_subsample)
    try:
        # Fast path: the run's configured subsample is pre-materialized, so
        # extraction only touches the actual training rows. Fallback: extract
        # all fit rows, then row-index — bit-identical, just slower.
        t0 = time.time()
        if (subsample > 0 and subsample == TRAIN_SUBSAMPLE
                and X_FIT_SUB_PERQ is not None):
            F_fit = extract_features_perq(X_FIT_SUB_PERQ, preproc)
            y_fit = Y_FIT_SUB
        else:
            F_fit = extract_features_perq(X_FIT_PERQ, preproc)
            y_fit = Y_FIT_JOINT
            if subsample > 0 and len(F_fit) > subsample:
                sub = de_common.subsample_indices(np.arange(len(F_fit)), subsample,
                                                  seed=VAL_SEED + 1)
                F_fit = F_fit[sub]
                y_fit = y_fit[sub]
        t_ext_fit = time.time() - t0
        t0 = time.time()
        F_val = extract_features_perq(X_VAL_PERQ, preproc)
        t_ext_val = time.time() - t0
        if F_fit.size == 0 or F_val.size == 0:
            return None

        if WORKER_DEVICE is not None and str(WORKER_DEVICE) != "cpu":
            dev = WORKER_DEVICE
        else:
            dev = torch.device("cuda:0") if torch.cuda.is_available() else torch.device("cpu")

        geomean, per_q, kan_stats, model = train_kanele_and_return_fidelity_multi_qubit(
            dict(kan_config), (F_fit, y_fit), (F_val, Y_VAL_JOINT),
            n_qubits=N_QUBITS, layout_order=QUBIT_LAYOUT_ORDER,
            device=dev, epochs=epochs, return_model=True,
        )
        if geomean is None or not np.isfinite(geomean):
            return {"_error": f"bad geomean {geomean}"}
        # Fold every MF/RMF exactly as the emitter will (the shared S' scan on
        # the fixed fit-split calibration shots), so the objective prices the
        # real (W', S'). An unfoldable design is one the emitter refuses.
        fold = None
        if model is not None and input_affine_codes is not None:
            a_cf, b_cf = input_affine_codes(model.input_layer, dev)
            start, flen = preproc["sig_start"], preproc["sig_length"]
            try:
                groups = _core.fold_groups(
                    X_CAL_PERQ, extract_features_perq(X_CAL_PERQ, preproc), preproc,
                    lambda k, rmf: _norm_mf_weights(k, rmf, start, flen),
                    a_cf, b_cf, int(kan_stats["layers_bitwidth"][0]))
            except ValueError as e:
                return {"_error": f"fold unbuildable: {e}"}
            fold = _core.fold_result(groups, N_QUBITS)
        # KAN area features from the trained model's exact truth tables (the
        # emitter's tables, one pass per layer); the KAN area predictor reads these.
        if model is not None and model_truth_tables_fast is not None:
            kan_stats["area_features"] = _core.kan_final_features(
                kan_stats["layers"], kan_stats["layers_bitwidth"], model_truth_tables_fast(model),
                kan_stats["grid_size"], kan_stats["spline_order"])
        del model

        # Per-qubit preprocessor resource prediction (logged; priced only by
        # the legacy "separate" realization). RMF doubles that qubit's block.
        per_qubit_res = []
        flen = preproc["sig_length"]
        for k in range(N_QUBITS):
            s_m = preproc["pre_shift"][k]
            s_n = 0
            nf = preproc["num_filter"][k]
            w_w = max(1, 14 - s_m)   # weight width matches 14-bit ADC samples
            r = predict_resources_dp(flen, nf, w_w, s_m, s_n)
            if preproc["use_rmf"][k]:
                r = dict(r)
                r["LUTs"] *= 2
                r["DSPs"] = r.get("DSPs", 0.0) * 2
            per_qubit_res.append(r)

        feature_bw_q = [feature_bitwidth_from_preproc(
            14, flen, preproc["num_filter"][k], preproc["pre_shift"][k],
            0, 2) for k in range(N_QUBITS)]

        return {
            "fidelity": float(geomean),
            "per_qubit_fidelity": per_q,
            "joint_accuracy": kan_stats.get("joint_accuracy"),
            "preproc": preproc,
            "kan_config": kan_config,
            "kan_stats": kan_stats,
            "per_qubit_res": per_qubit_res,
            "feature_bw_q": feature_bw_q,
            "kan_input_size": int(F_fit.shape[1]),
            "fold": fold,
            "timing": {"extract_fit_s": round(t_ext_fit, 2),
                       "extract_val_s": round(t_ext_val, 2),
                       "fit_s": kan_stats.get("t_fit_s"),
                       "score_s": kan_stats.get("t_score_s")},
        }
    except Exception as e:
        return {"_error": str(e)}


# Latency normalizer of the objective: 24 ns single-qubit, 32 ns multi-qubit
# under the measured model; 32 ns for every run under legacy.
LATENCY_TARGET_NS = 32.0 if COST_MODEL == "legacy" else _core.latency_target_ns(N_QUBITS)


def compute_cost(result, weights, debug=False):
    """The search objective — kanele_core.compute_cost (the single definition)
    with this run's settings: cost model (DE_MQ_COST_MODEL), realization
    (DE_MQ_REALIZATION), qubit count, acquisition window, latency target.
    Legacy: the KAN predictor's n_add / LUT-model defaults follow
    base.KAN_N_ADD / base.KAN_LUT_MODEL at call time. Measured: the fixed
    implementation option is priced and logged in info["options"]."""
    if COST_MODEL == "legacy":
        pset = _core.current_predictors(kan=predict_resources_kan,
                                        encoder=predict_resources_input_encoder)
    else:
        pset = _core.measured_predictors()
    cost, info = _core.compute_cost(
        result, weights, pset,
        realization=REALIZATION, n_qubits=N_QUBITS, window_end=WINDOW_END,
        t_s_ns=T_S_NS, latency_target_ns=LATENCY_TARGET_NS)
    if COST_MODEL != "legacy":
        info["cost_model"] = COST_MODEL
    if debug:
        print("[DEBUG] compute_cost ->", cost, info)
    return cost, info


def evaluate_vector_worker(vec, weights=(0.2, 0.6, 0.2), debug=False, n_gpus=1,
                           de_epochs=None, train_subsample=None, eval_seed=None):
    try:
        worker_init(n_gpus=n_gpus)
        seed = eval_seed if eval_seed is not None else \
            (int(time.time() * 1000) ^ abs(hash(tuple(vec)))) & 0xFFFFFFFF
        np.random.seed(seed)
        random.seed(seed)
        preproc, kan_config = decode_vector(vec)
        cfg_hash = str(preproc) + str(kan_config)
        res = run_experiment(preproc, kan_config, debug=debug,
                             de_epochs=de_epochs, train_subsample=train_subsample)
        if res is None:
            return (cfg_hash, None, None, {"_error": "empty_result"})
        if isinstance(res, dict) and res.get("_error"):
            return (cfg_hash, None, None, res)
        cost, info = compute_cost(res, weights=weights, debug=debug)
        return (cfg_hash, res, cost, info)
    except Exception as e:
        return (None, None, None, {"_error": str(e)})
    finally:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


# -----------------------
# DE orchestrator (checkpointed)
# -----------------------
def differential_evolution_discrete(run_dir, pop_size=20, gens=40, F=0.6, CR=0.9,
                                    weights=(0.2, 0.6, 0.2), parallel_jobs=4, n_gpus=1,
                                    init_seed=None, patience=40,
                                    pbest_size=10, enable_adaptation=True,
                                    enable_noise_gate=True,
                                    k_noise=1.0, resume=False):
    log_fname = os.path.join(run_dir, "de_log.yaml")

    state = de_common.load_checkpoint(run_dir) if resume else None

    if state is None:
        if init_seed is not None:
            random.seed(init_seed)
            np.random.seed(init_seed)
        state = {
            "gen": -1, "evals": 0, "mu_F": 0.5, "mu_CR": 0.5, "c": 0.1, "p": 0.1,
            "sigma_noise": 0.0, "eps_noise": 0.0, "stag_counter": 0,
            "no_improve_count": 0, "archive": [], "ledger_history": [],
            "best_history": [],
        }
        append_yaml_entry({"header": {
            "run_start_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "layout": QUBIT_LAYOUT_ORDER, "window_end": WINDOW_END,
            "pop_size": pop_size, "gens": gens, "weights": _safe_serialize(weights),
            "de_epochs": DE_EPOCHS, "train_subsample": TRAIN_SUBSAMPLE,
            "val_frac": VAL_FRAC, "val_seed": VAL_SEED,
            "enable_adaptation": enable_adaptation,
            "enable_noise_gate": enable_noise_gate,
        }}, log_fname=log_fname)

        pop = [random_individual() for _ in range(pop_size)]
        print(f"[DE MQ] layout={QUBIT_LAYOUT_ORDER} window_end={WINDOW_END} | "
              f"pop={pop_size} gens={gens} jobs={parallel_jobs} | "
              f"de_epochs={DE_EPOCHS} subsample={TRAIN_SUBSAMPLE or 'all'}")
        tasks = Parallel(n_jobs=parallel_jobs, backend="loky", prefer="processes")(
            delayed(evaluate_vector_worker)(vec, weights, False, n_gpus) for vec in pop)
        state["evals"] += pop_size

        pop_info = []
        for idx, (cfg_hash, res, cost, info) in enumerate(tasks):
            if res is not None:
                pop_info.append((cost, info, res))
                append_yaml_entry(make_yaml_entry(0, "init", idx, pop[idx], res, cost, info), log_fname)
            else:
                pop_info.append((math.inf, None, None))
                append_yaml_entry(make_yaml_entry(0, "init", idx, pop[idx], None, None, info,
                                                  extra={"note": "fail"}), log_fname)

        best_idx = int(np.argmin([ci[0] for ci in pop_info]))
        best_cost, best_info, best_res = pop_info[best_idx]

        if enable_noise_gate:
            probe_idx = np.random.choice(pop_size, min(3, pop_size), replace=False)
            probes = Parallel(n_jobs=parallel_jobs, backend="loky", prefer="processes")(
                delayed(evaluate_vector_worker)(pop[i], weights, False, n_gpus) for i in probe_idx)
            state["evals"] += len(probe_idx)
            diffs = []
            for i, out in zip(probe_idx, probes):
                if out[2] is not None and np.isfinite(pop_info[i][0]):
                    diffs.append(abs(pop_info[i][0] - out[2]))
                    pop_info[i] = ((pop_info[i][0] + out[2]) / 2.0, out[3], out[1])
            if diffs:
                state["sigma_noise"] = float(np.std(diffs) / np.sqrt(2))
                state["eps_noise"] = k_noise * state["sigma_noise"]

        state.update({
            "pop": pop, "pop_info": pop_info, "best_idx": best_idx,
            "best_cost": best_cost, "best_info": best_info, "best_res": best_res,
            "best_mean": best_cost, "best_history": [best_cost], "gen": 0,
        })
        de_common.save_checkpoint(run_dir, state)

    # ---- unpack mutable state ----
    pop = state["pop"]; pop_info = state["pop_info"]
    best_idx = state["best_idx"]; best_cost = state["best_cost"]
    best_info = state["best_info"]; best_res = state["best_res"]
    best_mean = state["best_mean"]; best_history = state["best_history"]
    evals = state["evals"]; archive = state["archive"]
    mu_F = state["mu_F"]; mu_CR = state["mu_CR"]; c = state["c"]; p = state["p"]
    sigma_noise = state["sigma_noise"]; eps_noise = state["eps_noise"]
    stag_counter = state["stag_counter"]; no_improve_count = state["no_improve_count"]
    start_gen = state["gen"]

    ledger = RunLedger()
    ledger.history = state["ledger_history"]
    archive_size = pop_size
    sigma_F = sigma_CR = 0.1
    R_eval = 5

    for g in range(start_gen, gens):
        S_F, S_CR = [], []
        gated_successes = 0

        if enable_noise_gate and g > 0 and g % R_eval == 0:
            out = evaluate_vector_worker(pop[best_idx], weights, False, n_gpus)
            evals += 1
            if out[2] is not None:
                best_history.append(out[2])
                best_mean = float(np.mean(best_history))
                if len(best_history) > 1:
                    sigma_noise = float(np.std(best_history))
                    eps_noise = k_noise * sigma_noise

        costs_now = [ci[0] if ci[0] is not None else math.inf for ci in pop_info]
        ranked = sorted(range(pop_size), key=lambda i: costs_now[i])
        pbest_pool = ranked[:max(1, int(p * pop_size))]

        trials, F_list, CR_list = [], [], []
        for i in range(pop_size):
            if enable_adaptation:
                while True:
                    F_i = np.random.standard_cauchy() * sigma_F + mu_F
                    if F_i > 0:
                        break
                F_i = min(F_i, 1.0)
                CR_i = float(np.clip(np.random.normal(mu_CR, sigma_CR), 0.0, 1.0))
            else:
                F_i, CR_i = F, CR
            F_list.append(F_i); CR_list.append(CR_i)

            pbest_idx = random.choice([k for k in pbest_pool if k != i] or pbest_pool)
            r1_idx = random.choice([k for k in range(pop_size) if k not in (i, pbest_idx)])
            combined = [pop[k] for k in range(pop_size) if k not in (i, pbest_idx, r1_idx)]
            combined.extend(archive)
            x_r2 = combined[random.randrange(len(combined))] if combined else pop[r1_idx]

            mutant = de_mutation_current_to_pbest(pop[i], pop[pbest_idx], pop[r1_idx], x_r2, F=F_i)
            trials.append(clamp_and_fix(de_crossover(pop[i], mutant, CR=CR_i), parent=pop[i]))

        trial_tasks = Parallel(n_jobs=parallel_jobs, backend="loky", prefer="processes")(
            delayed(evaluate_vector_worker)(vec, weights, False, n_gpus) for vec in trials)
        evals += pop_size

        # Per-eval step timing (averaged over this generation's trials)
        tms = [t[1]["timing"] for t in trial_tasks
               if t[1] is not None and t[1].get("timing")]
        if tms:
            avg = {k: float(np.mean([tm[k] for tm in tms if tm.get(k) is not None] or [0]))
                   for k in ("extract_fit_s", "extract_val_s", "fit_s", "score_s")}
            print(f"[TIMING] per-eval avg: extract fit {avg['extract_fit_s']:.1f}s + "
                  f"val {avg['extract_val_s']:.1f}s | train {avg['fit_s']:.1f}s | "
                  f"score {avg['score_s']:.1f}s", flush=True)

        for i in range(pop_size):
            cfg_hash, res_t, cost_t, info_t = trial_tasks[i]
            if res_t is None or not np.isfinite(cost_t):
                continue
            cost_c, info_c, res_c = pop_info[i]
            if cost_c is None or math.isinf(cost_c) or cost_t <= cost_c:
                if cost_c is not None and not math.isinf(cost_c):
                    archive.append(pop[i].copy())
                pop[i] = trials[i]
                pop_info[i] = (cost_t, info_t, res_t)
                improved = (cost_c is None or math.isinf(cost_c) or
                            (not enable_noise_gate) or (cost_c - cost_t) > eps_noise)
                if improved:
                    S_F.append(F_list[i]); S_CR.append(CR_list[i])
                    gated_successes += 1

        while len(archive) > archive_size:
            archive.pop(random.randrange(len(archive)))

        if enable_adaptation and S_F:
            mu_F = float(np.clip((1 - c) * mu_F + c * lehmer_mean(S_F), 0.05, 1.0))
            mu_CR = float(np.clip((1 - c) * mu_CR + c * arithmetic_mean(S_CR), 0.0, 1.0))

        costs_now = [ci[0] if ci[0] is not None else math.inf for ci in pop_info]
        curr_best_idx = int(np.argmin(costs_now))
        curr_best = costs_now[curr_best_idx]
        is_new_best = ((best_mean - curr_best) > eps_noise) if enable_noise_gate else (curr_best < best_mean)
        if is_new_best:
            best_mean = curr_best
            best_idx = curr_best_idx
            best_cost, best_info, best_res = pop_info[best_idx]
            best_history = [best_mean]
            stag_counter = 0
            no_improve_count = 0
        else:
            stag_counter += 1
            no_improve_count += 1

        append_yaml_entry(make_yaml_entry(g + 1, "gen_best", best_idx, pop[best_idx],
                                          best_res, best_cost, best_info), log_fname)

        # Per-generation top-10: rich entries so designs can be re-ranked
        # post hoc by other predictors. Parent process only.
        if LOG_TOP10:
            for rank_i, i in enumerate(sorted(range(pop_size), key=lambda j: costs_now[j])[:10]):
                if not np.isfinite(costs_now[i]):
                    continue
                c_i, info_i, res_i = pop_info[i]
                append_yaml_entry(make_yaml_entry(g + 1, f"gen_top10_r{rank_i}", i, pop[i],
                                                  res_i, c_i, info_i), log_fname)

        valid = [pop[i] for i in range(pop_size) if np.isfinite(costs_now[i])]
        div = float(np.mean(np.std(valid, axis=0))) if valid else 0.0
        ledger.record(g, evals, best_mean, curr_best, float(np.median(costs_now)),
                      gated_successes / max(1, pop_size), mu_F, mu_CR, len(S_F),
                      div, stag_counter, pop_size, p, sigma_noise)
        fid_best = (best_res or {}).get("fidelity")
        print(f"[DE MQ] Gen {g+1}/{gens} | best cost {best_mean:.6f} "
              f"(fid {fid_best if fid_best is None else f'{fid_best:.4f}'}) | "
              f"mu_F {mu_F:.3f} mu_CR {mu_CR:.3f} | stag {stag_counter}", flush=True)

        # ---- checkpoint ----
        state.update({
            "gen": g + 1, "evals": evals, "pop": pop, "pop_info": pop_info,
            "best_idx": best_idx, "best_cost": best_cost, "best_info": best_info,
            "best_res": best_res, "best_mean": best_mean, "best_history": best_history,
            "archive": archive, "mu_F": mu_F, "mu_CR": mu_CR, "c": c, "p": p,
            "sigma_noise": sigma_noise, "eps_noise": eps_noise,
            "stag_counter": stag_counter, "no_improve_count": no_improve_count,
            "ledger_history": ledger.history,
        })
        de_common.save_checkpoint(run_dir, state)

        if no_improve_count >= patience:
            print(f"[DE MQ EARLY STOP] No improvement for {patience} gens (at {g+1}).")
            break

    # ---- persist best summary (stage 2 and the retrains read the run dir) ----
    best_preproc, best_kan = decode_vector(pop[best_idx])
    summary = {
        "best_vector": [int(x) for x in pop[best_idx]],
        "best_preproc": _safe_serialize(best_preproc),
        "best_kan_config": _safe_serialize(best_kan),
        "best_cost": _safe_serialize(best_cost),
        "best_info": _safe_serialize(best_info),
        "best_val_fidelity": _safe_serialize((best_res or {}).get("fidelity")),
        "per_qubit_val_fidelity": _safe_serialize((best_res or {}).get("per_qubit_fidelity")),
        "layout": QUBIT_LAYOUT_ORDER, "window_end": WINDOW_END, "evals": evals,
    }
    with open(os.path.join(run_dir, "best_config.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(f"[DE MQ] Best config written to {run_dir}/best_config.json "
          f"(val fid {summary['best_val_fidelity']})")
    return summary


# -----------------------
# CLI / entry point
# -----------------------
def main(argv=None):
    """Stage-1 search; returns the best_config.json summary (None on error).
    argv: CLI arguments (default sys.argv[1:]).

    Layout, cost model and NO_RMF are read from the environment when this
    module is imported (DE_MQ_LAYOUT, DE_MQ_COST_MODEL, DE_MQ_NO_RMF): set
    them before importing it when calling main() from Python. The KANELE_*
    stage-1 training recipe is read when train_kanele is imported."""
    global WINDOW_END, DEMOD_CACHE, LABEL_CACHE, DE_EPOCHS, TRAIN_SUBSAMPLE
    global VAL_FRAC, VAL_SEED, REALIZATION, T_S_NS
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp_id", type=str, default=f"mq_{LAYOUT_TAG}_w{WINDOW_END}")
    ap.add_argument("--run_root", type=str, default=de_common.DEFAULT_RUN_ROOT)
    ap.add_argument("--resume", type=str, default=None, help="Existing run dir to resume")
    ap.add_argument("--window_end", type=int, default=500)
    ap.add_argument("--demod_cache", type=str, default=DEMOD_CACHE)
    ap.add_argument("--label_cache", type=str, default=LABEL_CACHE)
    ap.add_argument("--popsize", type=int, default=20)
    ap.add_argument("--gens", type=int, default=40)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--gpus", type=int, default=None)
    ap.add_argument("--devices", type=str, default=None,
                    help="'cpu' or comma-separated GPU ids (sets CUDA_VISIBLE_DEVICES; "
                         "default: inherit the environment)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--weights", type=str, default="0.2,0.6,0.2")
    ap.add_argument("--patience", type=int, default=40)
    ap.add_argument("--de_epochs", type=int, default=12)
    ap.add_argument("--train_subsample", type=int, default=0, help="0 = all fit rows")
    ap.add_argument("--val_frac", type=float, default=0.15)
    ap.add_argument("--val_seed", type=int, default=1234)
    ap.add_argument("--enable_adaptation", type=int, default=1)
    ap.add_argument("--enable_noise_gate", type=int, default=1)
    ap.add_argument("--realization", type=str, default=REALIZATION,
                    choices=["folded", "separate"],
                    help="encoding realization priced by the cost")
    ap.add_argument("--ts_ns", type=float, default=T_S_NS,
                    help="sample period for logged effective latency")
    ap.add_argument("--n_add", type=int, default=2)
    ap.add_argument("--kan_lut_model", type=str, default="linear_no_intercept",
                    choices=sorted(_KAN_LUT_MODELS.keys()))
    args = ap.parse_args(argv)
    if args.devices is not None:
        ids = [] if args.devices.strip().lower() == "cpu" else \
            [d.strip() for d in args.devices.split(",") if d.strip()]
        os.environ["CUDA_VISIBLE_DEVICES"] = ",".join(ids)
        if args.gpus is None:
            args.gpus = len(ids)

    # Resolve run-mode globals + mirror into env for loky workers
    WINDOW_END = int(args.window_end)
    DEMOD_CACHE = args.demod_cache
    LABEL_CACHE = args.label_cache
    DE_EPOCHS = int(args.de_epochs)
    TRAIN_SUBSAMPLE = int(args.train_subsample)
    VAL_FRAC = float(args.val_frac)
    VAL_SEED = int(args.val_seed)
    REALIZATION = args.realization
    T_S_NS = float(args.ts_ns)
    for k_env, v_env in [("DE_MQ_WINDOW_END", WINDOW_END), ("DE_MQ_DEMOD_CACHE", DEMOD_CACHE),
                         ("DE_MQ_LABEL_CACHE", LABEL_CACHE), ("DE_MQ_EPOCHS", DE_EPOCHS),
                         ("DE_MQ_SUBSAMPLE", TRAIN_SUBSAMPLE), ("DE_MQ_VAL_FRAC", VAL_FRAC),
                         ("DE_MQ_VAL_SEED", VAL_SEED),
                         ("DE_MQ_REALIZATION", REALIZATION), ("DE_MQ_TS_NS", T_S_NS),
                         ("DE_MQ_COST_MODEL", COST_MODEL),
                         ("DE_MQ_LAYOUT", " ".join(str(q) for q in QUBIT_LAYOUT_ORDER)),
                         ("DE_KAN_N_ADD", args.n_add), ("DE_KAN_LUT_MODEL", args.kan_lut_model)]:
        os.environ[k_env] = str(v_env)
    base.KAN_N_ADD = max(2, int(args.n_add))
    base.KAN_LUT_MODEL = args.kan_lut_model

    weights = tuple(float(x) for x in args.weights.split(","))
    assert len(weights) == 3, "--weights must be like '0.2,0.6,0.2'"
    n_gpus = args.gpus if args.gpus else torch.cuda.device_count()

    run_dir = de_common.make_run_dir(args.exp_id if args.resume is None
                                     else args.exp_id, args.run_root, args.resume)
    xs, ys = data_paths()
    if COST_MODEL == "measured" and REALIZATION != "folded":
        raise SystemExit("the measured cost model prices the folded realization only")
    # The stage-1 training recipe is env-only (KANELE_BATCH / _LR / _GPU_LOOP,
    # read by train_kanele at import; the loky workers inherit the env), so the
    # manifest records what this process sees and a resume must see the same.
    try:
        import train_kanele as _tk
        train_recipe = {"batch": _tk._BATCH_SIZE, "lr": _tk._LR, "gpu_loop": _tk._GPU_LOOP}
    except BaseException:
        train_recipe = None
    print(f"[MAIN] stage-1 training recipe: {train_recipe}", flush=True)
    if args.resume is None:
        de_common.write_manifest(run_dir, vars(args) | {"layout": QUBIT_LAYOUT_ORDER,
                                                        "train_recipe": train_recipe,
                                                        "vector_len": VECTOR_LEN,
                                                        "cost_model": COST_MODEL,
                                                        "no_rmf": NO_RMF, "template": TEMPLATE_MODE,
                                                        "gene_layout": f"mf_only_v2 (3*NQ+9 = {VECTOR_LEN}; h2_exists binary)",
                                                        "latency_target_ns": LATENCY_TARGET_NS},
                                 xs + ys)
    else:       # resume needs a bit-identical cost: refuse a cost-model mismatch
        with open(os.path.join(run_dir, "manifest.json")) as f:
            cfg_saved = json.load(f)["config"]
        run_model = cfg_saved.get("cost_model", "legacy")
        if run_model != COST_MODEL:
            raise SystemExit(f"resume refused: run {run_dir} was priced with cost model "
                             f"{run_model!r}; set DE_MQ_COST_MODEL={run_model} to resume it")
        if bool(cfg_saved.get("no_rmf", False)) != NO_RMF:
            raise SystemExit(f"resume refused: run {run_dir} was searched with no_rmf={cfg_saved.get('no_rmf', False)}, "
                             f"this process has DE_MQ_NO_RMF={int(NO_RMF)}")
        # Mixing two training recipes inside one search mixes two fitness functions.
        saved_tr = cfg_saved.get("train_recipe")
        if saved_tr is None:
            print(f"[WARN] {run_dir} has no recorded training recipe; cannot verify the "
                  f"KANELE_* training env (now {train_recipe}). Check the run's launch script.",
                  flush=True)
        elif saved_tr != train_recipe:
            raise SystemExit(
                f"resume refused: run {run_dir} trained its candidates with {saved_tr}, but this "
                f"process sees {train_recipe}. Set KANELE_BATCH / KANELE_LR / KANELE_GPU_LOOP "
                f"as at launch.")
    print(f"[MAIN] run_dir={run_dir} | {n_gpus} GPU(s)")

    summary = None
    try:
        summary = differential_evolution_discrete(
            run_dir, pop_size=args.popsize, gens=args.gens, weights=weights,
            parallel_jobs=args.jobs, n_gpus=n_gpus, init_seed=args.seed,
            patience=args.patience,
            enable_adaptation=bool(args.enable_adaptation),
            enable_noise_gate=bool(args.enable_noise_gate),
            resume=args.resume is not None,
        )
    except Exception:
        import traceback
        traceback.print_exc()
    finally:
        # As a script this process owns its children; called from Python the
        # caller does, so only the script entry runs the child cleanup.
        if __name__ == "__main__":
            gpu_cleanup(reason="de_kanele_multiqubit main exit")
    return summary


if __name__ == "__main__":
    main()
