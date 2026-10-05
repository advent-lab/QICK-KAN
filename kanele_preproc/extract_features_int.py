"""Integer integrator (boxcar) feature extraction."""

import numpy as np


def extract_features_int(X, Y, start, flen, s_n, s_m, num_filter):
    """Integrator features: s_m = pre-shift, s_n = post-accumulate shift."""
    end = start + flen
    window_size = max(1, flen // max(1, num_filter))

    sig_I_all = (X[:, start:end, 0].astype(np.int64) >> int(s_m))
    sig_Q_all = (X[:, start:end, 1].astype(np.int64) >> int(s_m))

    N_samples = X.shape[0]
    feats = np.zeros((N_samples, 2 * num_filter), dtype=np.int64)

    for w in range(num_filter):
        s, e = w*window_size, min((w+1)*window_size, flen)
        if s >= e:
            continue
        feats[:, w] = (np.sum(sig_I_all[:, s:e], axis=1) >> int(s_n))
        feats[:, num_filter + w] = (np.sum(sig_Q_all[:, s:e], axis=1) >> int(s_n))

    return feats, Y
