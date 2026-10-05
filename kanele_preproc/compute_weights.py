"""Matched-filter weight calculation."""

import numpy as np


def compute_weights(X, Y, start, end, qubit_id=None, layout_order=None):
    """Inverse-variance matched-filter weights, normalized to [-1, 1].

    weight(t) = mean_{state0}(X_t) - mean_{state1}(X_t)
                ---------------------------------------
                  var_{state0}(X_t) + var_{state1}(X_t)
    then divided by the global max |weight| over I and Q so the envelope lands
    in [-1, 1] (the quantizer scales that to the integer weight range).

    Args:
        X:            (N, T, 2) demodulated samples for ONE qubit's IF.
        Y:            (N,) or (N, n_qubits) labels. If 2-D, the column for this
                      qubit is selected via layout_order.index(qubit_id).
        start, end:   window indices on the time axis.
        qubit_id, layout_order: used only to pick the label column when Y is 2-D.

    Returns:
        (weight_I, weight_Q), each (end - start,) float32 in [-1, 1].
    """
    # --- resolve the label vector for this qubit ---
    Y = np.asarray(Y)
    if Y.ndim == 2:
        if layout_order is not None and qubit_id is not None:
            col = list(layout_order).index(qubit_id)
        else:
            col = 0
        y_vec = Y[:, col]
    else:
        y_vec = Y

    W = end - start
    mask0 = (y_vec == 0)
    mask1 = (y_vec == 1)

    # Need at least 2 traces per class for a meaningful variance.
    if mask0.sum() < 2 or mask1.sum() < 2:
        return (np.zeros(W, dtype=np.float32), np.zeros(W, dtype=np.float32))

    seg = X[:, start:end, :].astype(np.float64)   # (N, W, 2)

    mean_I0 = seg[mask0, :, 0].mean(axis=0); mean_Q0 = seg[mask0, :, 1].mean(axis=0)
    mean_I1 = seg[mask1, :, 0].mean(axis=0); mean_Q1 = seg[mask1, :, 1].mean(axis=0)

    var_I0 = seg[mask0, :, 0].var(axis=0);   var_Q0 = seg[mask0, :, 1].var(axis=0)
    var_I1 = seg[mask1, :, 0].var(axis=0);   var_Q1 = seg[mask1, :, 1].var(axis=0)

    eps = 1e-12
    weight_I = np.nan_to_num((mean_I0 - mean_I1) / (var_I0 + var_I1 + eps))
    weight_Q = np.nan_to_num((mean_Q0 - mean_Q1) / (var_Q0 + var_Q1 + eps))

    # Max-magnitude normalization across BOTH quadratures (one shared scale).
    max_w = max(np.max(np.abs(weight_I)), np.max(np.abs(weight_Q)))
    if max_w > 0:
        weight_I = weight_I / max_w
        weight_Q = weight_Q / max_w

    return weight_I.astype(np.float32), weight_Q.astype(np.float32)
