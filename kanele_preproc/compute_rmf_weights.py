"""Relaxation matched-filter (RMF) weight calculation."""

import numpy as np


def compute_rmf_weights(X, Y, start, end):
    mask_0 = (Y == 0)
    mask_1 = (Y == 1)

    X0 = X[mask_0, start:end, :]
    X1 = X[mask_1, start:end, :]

    if len(X0) < 2 or len(X1) < 2:
        return (np.zeros(end - start, dtype=np.float32),
                np.zeros(end - start, dtype=np.float32))

    means0 = X0.mean(axis=1)
    means1 = X1.mean(axis=1)

    centroid0 = means0.mean(axis=0)
    centroid1 = means1.mean(axis=0)

    radius = np.linalg.norm(centroid0 - centroid1) / 2.0

    distances_to_c0 = np.linalg.norm(means1 - centroid0, axis=1)
    relax_indices = np.where(distances_to_c0 <= radius)[0]

    if len(relax_indices) < 2:
        return (np.zeros(end - start, dtype=np.float32),
                np.zeros(end - start, dtype=np.float32))

    X_relax = X1[relax_indices]

    mean_I0 = X0[:, :, 0].mean(axis=0)
    mean_Q0 = X0[:, :, 1].mean(axis=0)
    mean_I_relax = X_relax[:, :, 0].mean(axis=0)
    mean_Q_relax = X_relax[:, :, 1].mean(axis=0)

    var_I0 = X0[:, :, 0].var(axis=0)
    var_Q0 = X0[:, :, 1].var(axis=0)
    var_I_relax = X_relax[:, :, 0].var(axis=0)
    var_Q_relax = X_relax[:, :, 1].var(axis=0)

    eps = 1e-12
    var_diff_I = var_I0 + var_I_relax + eps
    var_diff_Q = var_Q0 + var_Q_relax + eps

    weight_I = np.nan_to_num((mean_I0 - mean_I_relax) / var_diff_I)
    weight_Q = np.nan_to_num((mean_Q0 - mean_Q_relax) / var_diff_Q)

    max_w = max(np.max(np.abs(weight_I)), np.max(np.abs(weight_Q)))
    if max_w > 0:
        weight_I /= max_w
        weight_Q /= max_w

    return weight_I.astype(np.float32), weight_Q.astype(np.float32)
