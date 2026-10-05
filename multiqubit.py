"""Multi-qubit label conventions and fidelity metrics."""

import numpy as np

QUBIT_LAYOUT_ORDER = [5, 4, 3, 2, 1]   # all 5 qubits


def extract_qubit_labels_multi(y: np.ndarray,
                               layout_order=QUBIT_LAYOUT_ORDER) -> np.ndarray:
    """(N,) raw joint ints -> (N, n_qubits) bit matrix, col k = layout_order[k]."""
    y_int = y.astype(np.int32)
    cols = [(y_int >> (q_id - 1)) & 1 for q_id in layout_order]
    return np.stack(cols, axis=1).astype(np.int32)


def pack_compact_joint(per_qubit_bits: np.ndarray,
                       layout_order=QUBIT_LAYOUT_ORDER) -> np.ndarray:
    """(N, n_qubits) bit matrix -> (N,) compact joint ints (bit k = col k)."""
    n_q = len(layout_order)
    if per_qubit_bits.shape[1] != n_q:
        raise ValueError(
            f"pack_compact_joint: expected (N, {n_q}) input, got {per_qubit_bits.shape}")
    joint = np.zeros(per_qubit_bits.shape[0], dtype=np.int64)
    for k in range(n_q):
        joint |= (per_qubit_bits[:, k].astype(np.int64) << k)
    return joint


def joint_to_per_qubit(joint: np.ndarray,
                       layout_order=QUBIT_LAYOUT_ORDER) -> np.ndarray:
    """(N,) compact joint ints -> (N, n_qubits) bit matrix (bit k = col k)."""
    j_int = joint.astype(np.int64)
    cols = [(j_int >> k) & 1 for k in range(len(layout_order))]
    return np.stack(cols, axis=1).astype(np.int32)


def per_qubit_fidelity_from_joint(joint_pred: np.ndarray,
                                  joint_true: np.ndarray,
                                  layout_order=QUBIT_LAYOUT_ORDER):
    """
    Per-qubit balanced fidelity F_q = 1 - 0.5*(FPR_q + FNR_q) from compact
    joint predictions/labels, plus the geometric mean over qubits.

    Returns: (geomean: float, per_qubit_fidelity: dict qubit_id -> fidelity)
    """
    pred_bits = joint_to_per_qubit(joint_pred, layout_order)
    true_bits = joint_to_per_qubit(joint_true, layout_order)
    per_q = {}
    fids = []
    for k, q_id in enumerate(layout_order):
        p = pred_bits[:, k]
        t = true_bits[:, k]
        n0 = int((t == 0).sum())
        n1 = int((t == 1).sum())
        fp = int(((p == 1) & (t == 0)).sum())
        fn = int(((p == 0) & (t == 1)).sum())
        fpr = fp / n0 if n0 > 0 else 0.0
        fnr = fn / n1 if n1 > 0 else 0.0
        f_q = max(1e-6, 1.0 - 0.5 * (fpr + fnr))  # floor avoids log(0) in geomean
        per_q[int(q_id)] = float(f_q)
        fids.append(f_q)
    geomean = float(np.exp(np.mean(np.log(np.asarray(fids)))))
    return geomean, per_q


def geomean_fidelity(per_qubit_fid, exclude=()):
    """Geometric mean over per-qubit fidelities, optionally excluding qubits."""
    ex = {int(e) for e in exclude}
    vals = [float(f) for q, f in per_qubit_fid.items() if int(q) not in ex]
    if not vals:
        return float("nan")
    v = np.maximum(1e-6, np.asarray(vals, dtype=np.float64))
    return float(np.exp(np.mean(np.log(v))))
