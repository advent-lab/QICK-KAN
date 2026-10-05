"""Integer matched-filter feature extraction."""

import numpy as np

from .quantize_weights import quantize_weights


def extract_features_mf(X, Y, start, flen, weight_I, weight_Q, s_n, s_m, num_filter):
    """Matched-filter features: s_m = pre-shift, s_n = post-accumulate shift."""
    end = start + flen
    int_weight_I = quantize_weights(weight_I, (14 - int(s_m))).astype(np.int64)
    int_weight_Q = quantize_weights(weight_Q, (14 - int(s_m))).astype(np.int64)
    window_size = max(1, flen // max(1, num_filter))

    sig_I_all = (X[:, start:end, 0].astype(np.int64) >> int(s_m))
    sig_Q_all = (X[:, start:end, 1].astype(np.int64) >> int(s_m))

    N_samples = X.shape[0]
    feats = np.zeros((N_samples, 2 * num_filter), dtype=np.int64)

    for w in range(num_filter):
        s, e = w*window_size, min((w+1)*window_size, flen)
        if s >= e:
            continue
        feats[:, w] = (np.dot(sig_I_all[:, s:e], int_weight_I[s:e]) >> int(s_n))
        feats[:, num_filter + w] = (np.dot(sig_Q_all[:, s:e], int_weight_Q[s:e]) >> int(s_n))

    return feats, Y
