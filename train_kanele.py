"""Training interface for quantized Kolmogorov-Arnold networks (KANQuant)."""

import os
import sys
import time
from typing import Any, Dict, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

# --- KANELE imports (src modules import each other bare, so add src to path) ---
import qk_config
KANELE_SRC = qk_config.KANELE_SRC
if KANELE_SRC not in sys.path:
    sys.path.insert(0, KANELE_SRC)

from KANQuant import KANQuant                       # noqa: E402
from quant import QuantBrevitasActivation, ScalarBiasScale  # noqa: E402
from brevitas.nn import QuantHardTanh               # noqa: E402
from brevitas.core.scaling import ParameterScaling  # noqa: E402
from brevitas.core.quant import QuantType           # noqa: E402

ArrayLike = Any

# Default epoch count when the caller passes none.
_DE_EPOCHS = 15
_BATCH_SIZE = int(os.environ.get("KANELE_BATCH", "512"))
_LR = float(os.environ.get("KANELE_LR", "1e-3"))
_GPU_LOOP = os.environ.get("KANELE_GPU_LOOP", "0") == "1"
_WEIGHT_DECAY = 1e-5
_LR_GAMMA = 0.998
# Pruning schedule (see KANQuant.prune_below_threshold)
_PRUNE_THRESHOLD = 0.1
_PRUNE_TARGET_EPOCH = 10
_PRUNE_WARMUP_EPOCHS = 3

_FP32_EXACT_LIMIT = 1 << 24  # int -> float32 casts are exact below this
_fp32_inexact_warned = False


# -----------------------
# Helpers
# -----------------------
def _to_torch_xy(X, Y):
    """Validate + convert integer features / labels to torch tensors.

    X holds integer-valued features (bit-precise preprocessor outputs). The
    float32 cast is exact only for |x| < 2^24; raw-accumulator features
    legitimately reach ~2^33, so this is a WARNING, not an error: the rounding
    is bounded at 2^-24 RELATIVE (far below one code bin, whose width scales
    with the same feature range) and perturbs only the TRAINING forward. The
    threshold export runs in float64 and the hardware-encoding evaluation
    encodes via integer searchsorted, so every reported number is exact; the
    emitter's drift check is the end-to-end watchdog."""
    global _fp32_inexact_warned
    X = np.asarray(X)
    Y = np.asarray(Y)
    mx = np.abs(X).max(initial=0)
    if mx >= _FP32_EXACT_LIMIT and not _fp32_inexact_warned:
        _fp32_inexact_warned = True
        print(f"[train_kanele] NOTE: feature magnitude {mx} >= 2^24 - float32 "
              f"training forward is rounded (rel <= 2^-24); threshold export "
              f"and hardware-encoding eval remain exact.",
              flush=True)
    x = torch.tensor(X, dtype=torch.float32)
    y = torch.tensor(Y, dtype=torch.long).reshape(-1)
    return x, y


def _build_input_layer(num_features: int, input_bitwidth: int, device) -> QuantBrevitasActivation:
    """Quantized input layer: BatchNorm1d + ScalarBiasScale + QuantHardTanh.

    Same pattern as KANELE benchmarks/JSC_CERNBox/train_quant.py. The BN/bias
    pre-transforms are float during training but reduce to per-feature integer
    threshold comparisons at deployment (see export_input_thresholds).
    """
    bn_in = nn.BatchNorm1d(num_features)
    nn.init.constant_(bn_in.weight.data, 1)
    nn.init.constant_(bn_in.bias.data, 0)
    input_bias = ScalarBiasScale(scale=False, bias_init=-0.25)
    return QuantBrevitasActivation(
        QuantHardTanh(
            bit_width=int(input_bitwidth),
            max_val=1.0,
            min_val=-1.0,
            act_scaling_impl=ParameterScaling(1.33),
            quant_type=QuantType.INT,
            return_quant_tensor=False,
        ),
        pre_transforms=[bn_in, input_bias],
        cuda=(device.type == "cuda"),
    ).to(device)


def _make_kan_config(kan_config: Dict[str, Any], num_features: int,
                     num_classes: int = 2) -> Dict[str, Any]:
    """Build the KANQuant config dict from the DE-level kan_config.

    Required kan_config keys:
      - "hidden_layers": list of widths (or "hidden1" [+ "hidden2"])
      - "input_bitwidth": int
      - "hidden_bitwidth": int
      - "grid_size": int
      - "spline_order": int
    Optional:
      - "output_bitwidth": int (default: hidden_bitwidth)
      - "prune_threshold" / "target_epoch" / "warmup_epochs"
    """
    # "hidden_layers" (list of widths) takes precedence over hidden1/hidden2
    # and allows arbitrarily deep KANs.
    if kan_config.get("hidden_layers"):
        hidden = [int(h) for h in kan_config["hidden_layers"] if int(h) > 0]
    else:
        h1 = int(kan_config["hidden1"])
        h2 = int(kan_config.get("hidden2", 0))
        hidden = [h1] + ([h2] if h2 > 0 else [])
    if not hidden:
        raise ValueError("KAN needs at least one hidden layer")
    in_bw = int(kan_config["input_bitwidth"])
    hid_bw = int(kan_config["hidden_bitwidth"])
    out_bw = int(kan_config.get("output_bitwidth", hid_bw))

    layers = [num_features] + hidden + [num_classes]
    layers_bitwidth = [in_bw] + [hid_bw] * len(hidden) + [out_bw]

    return {
        "layers": layers,
        "layers_bitwidth": layers_bitwidth,
        "grid_size": int(kan_config["grid_size"]),
        "spline_order": int(kan_config["spline_order"]),
        "grid_eps": float(kan_config.get("grid_eps", 0.05)),
        "grid_range": list(kan_config.get("grid_range", [-2, 2])),
        "base_activation": str(kan_config.get("base_activation", "nn.SiLU")),
        "prune_threshold": float(kan_config.get("prune_threshold", _PRUNE_THRESHOLD)),
        "target_epoch": int(kan_config.get("target_epoch", _PRUNE_TARGET_EPOCH)),
        "warmup_epochs": int(kan_config.get("warmup_epochs", _PRUNE_WARMUP_EPOCHS)),
    }


def model_truth_tables_fast(model: KANQuant) -> Dict[str, Any]:
    """The KANELE truth tables of a trained model (the tables KAN_LUT writes
    as edge ROMs), computed in ONE pass per layer instead of KAN_LUT's
    per-edge loop. Same float32 operations per entry:
    base_activation(x)[:, j] * base_weight[o, j]; the spline dot product over
    the coefficients; selector * (base + spline) / scale; round; clip. The
    emitter asserts equality with KAN_LUT's tables on every design."""
    import copy
    m = copy.deepcopy(model).to("cpu").eval()
    out = {}
    with torch.inference_mode():
        for i, layer in enumerate(m.layers):
            ss = (m.input_layer.get_state_space(False) if i == 0
                  else m.layers[i - 1].output_quantizer.get_state_space(False)).to("cpu")
            x = ss.unsqueeze(0).repeat(layer.in_features, 1).T                 # (S, in)
            B = layer.b_splines(x)                                              # (S, in, C)
            base = layer.base_activation(x)                                     # (S, in)
            W = layer.scaled_spline_weight                                      # (out, in, C)
            sel = layer.spline_selector                                         # (out, in)
            scale, _ = layer.output_quantizer.get_scale_factor_bits(False)
            bs = layer.output_quantizer.get_bin_state_space(False)
            lo, hi = int(bs.min()), int(bs.max())
            for j in range(layer.in_features):
                Bj = B[:, j, :].contiguous()
                for o in range(layer.out_features):
                    # the per-edge matrix-vector product KAN_LUT runs (a batched
                    # matmul sums in another order and flips rare .5 roundings)
                    spl = torch.nn.functional.linear(Bj, W[o, j, :])
                    bo = base[:, j] * layer.base_weight[o, j]
                    v = ((sel[o, j] * (bo + spl)) / scale).round().to(torch.int).clamp(lo, hi).tolist()
                    out[f"{i}_{j}_{o}"] = {"acive": int(sel[o, j].item()), "values_int": v}
    return out


def _edge_stats(model: KANQuant) -> Dict[str, Any]:
    """Per-layer active spline-edge counts after pruning (each edge = 1 LUT)."""
    active_edges, total_edges, max_fan_in = [], [], []
    for layer in model.layers:
        active_edges.append(int(layer.spline_selector.sum().item()))
        total_edges.append(int(layer.spline_selector.numel()))
        # Active edges per output channel determine adder-tree fan-in.
        max_fan_in.append(int(layer.spline_selector.sum(dim=1).max().item()))
    return {
        "active_edges": active_edges,
        "total_edges": total_edges,
        "max_fan_in": max_fan_in,
        "remaining_fraction": float(sum(active_edges) / max(1, sum(total_edges))),
    }


def _fit(model, x_train, y_train, cfg, epochs, device, verbose=False):
    """Training loop only (Adam + ExponentialLR + CE + per-epoch pruning)."""
    if _GPU_LOOP and device.type == "cuda":
        return _fit_gpu(model, x_train, y_train, cfg, epochs, device, verbose)
    train_loader = DataLoader(
        TensorDataset(x_train, y_train), batch_size=_BATCH_SIZE, shuffle=True,
        pin_memory=(device.type == "cuda"),
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=_LR, weight_decay=_WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.ExponentialLR(optimizer, gamma=_LR_GAMMA)
    criterion = nn.CrossEntropyLoss()

    for epoch in range(epochs):
        model.train()
        for xb, yb in train_loader:
            xb = xb.to(device, non_blocking=True)
            yb = yb.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(xb), yb)
            loss.backward()
            optimizer.step()
        scheduler.step()

        remaining = model.prune_below_threshold(
            threshold=cfg["prune_threshold"], epoch=epoch,
            target_epoch=cfg["target_epoch"], warmup_epochs=cfg["warmup_epochs"],
        )
        if verbose:
            print(f"[KANELE] epoch {epoch+1}/{epochs} remaining_edges={float(remaining):.4f}",
                  flush=True)


def _fit_gpu(model, x_train, y_train, cfg, epochs, device, verbose=False):
    """_fit with the data resident on the GPU (KANELE_GPU_LOOP=1). Same optimizer,
    schedule, pruning and per-epoch shuffle draws as the DataLoader loop: the
    iterator's base seed, then RandomSampler's seed -> randperm; consecutive
    _BATCH_SIZE slices of the permutation."""
    xg, yg = x_train.to(device), y_train.to(device)
    n = len(x_train)
    optimizer = torch.optim.Adam(model.parameters(), lr=_LR, weight_decay=_WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.ExponentialLR(optimizer, gamma=_LR_GAMMA)
    criterion = nn.CrossEntropyLoss()
    for epoch in range(epochs):
        model.train()
        torch.empty((), dtype=torch.int64).random_()                      # DataLoader iterator base seed
        seed = int(torch.empty((), dtype=torch.int64).random_().item())   # RandomSampler seed
        g = torch.Generator()
        g.manual_seed(seed)
        perm = torch.randperm(n, generator=g).to(device)
        for i in range(0, n, _BATCH_SIZE):
            idx = perm[i:i + _BATCH_SIZE]
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(xg[idx]), yg[idx])
            loss.backward()
            optimizer.step()
        scheduler.step()
        remaining = model.prune_below_threshold(
            threshold=cfg["prune_threshold"], epoch=epoch,
            target_epoch=cfg["target_epoch"], warmup_epochs=cfg["warmup_epochs"],
        )
        if verbose:
            print(f"[KANELE] epoch {epoch+1}/{epochs} remaining_edges={float(remaining):.4f}",
                  flush=True)


def _test_loader(x_test, y_test, device):
    return DataLoader(
        TensorDataset(x_test, y_test), batch_size=_BATCH_SIZE, shuffle=False,
        pin_memory=(device.type == "cuda"),
    )


def _joint_predictions(model, loader, device) -> np.ndarray:
    """Argmax class predictions over a loader, as a numpy int array."""
    model.eval()
    preds = []
    with torch.no_grad():
        for xb, _ in loader:
            xb = xb.to(device, non_blocking=True)
            preds.append(model(xb).argmax(dim=1).cpu())
    return torch.cat(preds).numpy()


# -----------------------
# Public API
# -----------------------
def train_kanele_and_return_fidelity_multi_qubit(
    kan_config: Dict[str, Any],
    train_data: Tuple[ArrayLike, ArrayLike],
    test_data: Tuple[ArrayLike, ArrayLike],
    *,
    n_qubits: int,
    layout_order=None,
    device: Optional[torch.device] = None,
    epochs: Optional[int] = None,
    verbose: bool = False,
    return_model: bool = False,
) -> Tuple[float, Dict[int, float], Dict[str, Any]]:
    """
    Trains the KAN on COMPACT joint labels (2^n_qubits output classes) and
    scores per-qubit balanced fidelity F_q = 1 - 0.5*(FPR_q + FNR_q) from the
    joint argmax predictions on test_data (the validation split in the search).

    Label convention (see multiqubit.py): bit position k of the joint label
    holds the outcome of layout_order[k].

    Returns (geomean_fidelity, per_qubit_fidelity dict, stats[, model]).
    """
    from multiqubit import per_qubit_fidelity_from_joint

    if n_qubits < 1:
        raise ValueError(f"n_qubits must be >= 1 (got {n_qubits})")
    k = 1 << n_qubits
    if layout_order is None:
        layout_order = list(range(n_qubits, 0, -1))
    if len(layout_order) != n_qubits:
        raise ValueError(f"layout_order length {len(layout_order)} != n_qubits {n_qubits}")
    if device is None:
        device = torch.device("cuda:0") if torch.cuda.is_available() else torch.device("cpu")

    x_train, y_train = _to_torch_xy(*train_data)
    x_test, y_test = _to_torch_xy(*test_data)
    if x_train.numel() == 0 or x_test.numel() == 0:
        raise ValueError("Empty X provided to train_kanele_and_return_fidelity_multi_qubit().")
    y_min, y_max = int(y_train.min().item()), int(y_train.max().item())
    if y_min < 0 or y_max >= k:
        raise ValueError(f"Compact joint labels expected in [0, {k}). Got min={y_min}, max={y_max}.")

    num_features = int(x_train.size(1))
    cfg = _make_kan_config(kan_config, num_features, num_classes=k)

    input_layer = _build_input_layer(num_features, cfg["layers_bitwidth"][0], device)
    model = KANQuant(cfg, input_layer, device).to(device)

    _t0 = time.time()
    _fit(model, x_train, y_train, cfg,
         epochs=(epochs if epochs is not None else _DE_EPOCHS),
         device=device, verbose=verbose)
    t_fit = time.time() - _t0

    _t0 = time.time()
    joint_pred = _joint_predictions(model, _test_loader(x_test, y_test, device), device)
    geomean, per_q = per_qubit_fidelity_from_joint(joint_pred, y_test.numpy(), layout_order)
    t_score = time.time() - _t0

    stats = _edge_stats(model)
    stats["joint_accuracy"] = float((joint_pred == y_test.numpy()).mean())
    stats["layers"] = cfg["layers"]
    stats["layers_bitwidth"] = cfg["layers_bitwidth"]
    stats["grid_size"] = cfg["grid_size"]
    stats["spline_order"] = cfg["spline_order"]
    stats["per_qubit_fidelity"] = per_q
    stats["n_qubits"] = int(n_qubits)
    stats["layout_order"] = list(layout_order)
    stats["t_fit_s"] = round(t_fit, 2)
    stats["t_score_s"] = round(t_score, 2)
    if return_model:
        return geomean, per_q, stats, model
    return geomean, per_q, stats


@torch.no_grad()
def _affine_probe(input_layer: QuantBrevitasActivation, device):
    """(a, b) float64 per feature of the input pre-transform y = a*x + b.

    Probed with a LARGE step: probing at x=1 makes a = f(1)-f(0) a
    catastrophic float32 cancellation for tiny-slope features (feature ranges
    ~1e6). A 2^20 step makes the difference O(20); the midpoint probe asserts
    the pipeline really is affine. The emitter uses the same probe."""
    bn = input_layer.pre_transforms[0]
    num_features = bn.num_features
    probe_x = float(1 << 20)
    x = torch.zeros(3, num_features, device=device)
    x[1, :] = probe_x
    x[2, :] = probe_x / 2
    with torch.no_grad():
        y = input_layer.apply_pre_transforms(x).double().cpu()
    b = y[0].numpy()
    a = ((y[1] - y[0]) / probe_x).numpy()
    mid_err = (y[2] - (y[0] + y[1]) / 2).abs().numpy()
    if not (mid_err <= 1e-4 * np.maximum((y[1] - y[0]).abs().numpy(), 1e-12)).all():
        raise ValueError(f"Input pre-transform is not affine (midpoint error {mid_err.max():.3e}).")
    # a <= 0 would flip the comparison direction, which the hardware does not
    # implement: report it instead of hiding it.
    if not (a > 0).all():
        raise ValueError("Degenerate or negative affine input slope (a <= 0 for some feature).")
    return a, b


@torch.no_grad()
def input_affine_codes(input_layer: QuantBrevitasActivation, device):
    """The input pipeline as an affine map into CODE units, per feature:
    code = floor(a_cf * x + b_cf + 1/2) before saturation (float64, shape
    (F,) each) - the probed slope/offset divided by the quantizer's level
    spacing, offset from its lowest level. Exactly the emitter's a_cf / b_cf
    (rtl/emit_mq_design.py; manifest a_f_codes_per_unit = a_cf). The search
    uses it at every evaluation to pick the fold scale S' on calibration shots."""
    input_layer.eval()
    a, b = _affine_probe(input_layer, device)
    is_cuda = device.type == "cuda"
    levels64 = input_layer.get_state_space(is_cuda).flatten().sort().values.detach().double().cpu().numpy()
    scale_t, _ = input_layer.get_scale_factor_bits(is_cuda)
    delta = float(scale_t.detach().double())
    n_lv = len(levels64)
    l0 = -(n_lv // 2) * delta
    if not np.abs(levels64 - (l0 + np.arange(n_lv) * delta)).max() < 1e-5 * delta:
        raise ValueError("input state space is not the uniform grid l0 + k*delta")
    return a / delta, (b - l0) / delta


@torch.no_grad()
def export_input_thresholds(input_layer: QuantBrevitasActivation, device) -> np.ndarray:
    """
    Reduce the float input pipeline (BatchNorm + bias + QuantHardTanh) to
    per-feature INTEGER decision thresholds, so the FPGA front-end is a bank
    of integer comparators - bit-exact with the trained model.

    The pre-transforms are affine per feature: y = a*x + b. We recover (a, b)
    by probing at x = 0, X and X/2 (X = 2^20), then map the quantizer's level
    midpoints back to feature units in float64 and snap to integers (ceil),
    since features are integers.

    Returns: int64 array of shape (num_features, 2^bits - 1).
    """
    input_layer.eval()
    is_cuda = device.type == "cuda"

    # Quantizer output levels (float state space), sorted ascending
    levels = input_layer.get_state_space(is_cuda).flatten().sort().values
    levels64 = levels.detach().double().cpu().numpy()
    midpoints = (levels64[:-1] + levels64[1:]) / 2.0  # decision boundaries in y-units

    a, b = _affine_probe(input_layer, device)

    # x_thresh = (y_mid - b) / a ; ceil to the first integer at/above the boundary.
    xt = np.ceil((midpoints[None, :] - b[:, None]) / a[:, None]).astype(np.int64)
    assert (np.diff(xt, axis=1) >= 0).all()
    return xt
