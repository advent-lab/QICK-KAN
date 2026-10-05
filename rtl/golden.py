"""Integer golden models of the folded matched filter and fold selection."""

import numpy as np

SAMPLE_IN_W = 14


def _spw(flen, num_filter):
    return max(1, flen // max(1, num_filter))


# ---------------------------------------------------------------------------
# Folded matched filter
# ---------------------------------------------------------------------------
def folded_window_acc(X, s_m, wfI, wfQ, preload, num_filter):
    """Per-window folded accumulators sum x~ w' + B'_w (before >> S')."""
    X = np.asarray(X)
    spw = _spw(X.shape[1], num_filter)
    sig_I = X[:, :, 0].astype(np.int64) >> int(s_m)
    sig_Q = X[:, :, 1].astype(np.int64) >> int(s_m)
    wfI = np.asarray(wfI, dtype=np.int64)
    wfQ = np.asarray(wfQ, dtype=np.int64)
    P = np.asarray(preload, dtype=np.int64)
    acc = np.empty((len(X), 2 * num_filter), dtype=np.int64)
    for w in range(num_filter):
        s0, e0 = w * spw, (w + 1) * spw
        acc[:, w] = sig_I[:, s0:e0] @ wfI[s0:e0] + P[w]
        acc[:, num_filter + w] = sig_Q[:, s0:e0] @ wfQ[s0:e0] + P[num_filter + w]
    return acc


def golden_folded_mf(X, s_m, wfI, wfQ, preload, S2, b, num_filter):
    """codes (n, 2*num_filter) = sat_[0,2^b-1]((sum x~ w' + B'_w) >> S').
    preload is (2*num_filter,) in [I windows, Q windows] order."""
    acc = folded_window_acc(X, s_m, wfI, wfQ, preload, num_filter)
    return np.clip(acc >> int(S2), 0, (1 << b) - 1)


FOLD_AGREE_MIN = 0.995      # tier-1 acceptance: folded == table codes on >= 99.5 %



def fold_weights(qI, qQ, a_g, b_g, S2, num_filter, s_n=0):
    """The folded constants at scale S': w' = rint(a_f q 2^(S'-s_n)) per
    sample (a_f of the sample's window/channel) and the per-window preloads
    B' = round(b_f 2^S') + 2^(S'-1) (the +half turns >> S' into round).
    Returns (wfI, wfQ, P, ideal_I, ideal_Q)."""
    spw = _spw(len(qI), num_filter)
    a_g = np.asarray(a_g, dtype=np.float64)
    a_smp_I, a_smp_Q = np.repeat(a_g[:num_filter], spw), np.repeat(a_g[num_filter:], spw)
    scale = 2.0 ** (S2 - s_n)
    ideal_I, ideal_Q = a_smp_I * scale * qI, a_smp_Q * scale * qQ
    wfI, wfQ = np.rint(ideal_I).astype(np.int64), np.rint(ideal_Q).astype(np.int64)
    P = np.array([int(round(b_g[f] * (1 << S2))) + (1 << (S2 - 1)) for f in range(2 * num_filter)],
                 dtype=np.int64)
    return wfI, wfQ, P, ideal_I, ideal_Q


def fold_scan_s2(X_win, s_m, qI, qQ, a_g, b_g, codes_ref, b, num_filter, s_n=0):
    """Select fold scale S2 for matched filter constants."""
    trace = []
    for S2 in range(16, 31):
        wfI, wfQ, P, _, _ = fold_weights(qI, qQ, a_g, b_g, S2, num_filter, s_n)
        cf = golden_folded_mf(X_win, s_m, wfI, wfQ, P, S2, b, num_filter)
        d = np.abs(cf - codes_ref)
        maxd, agree = int(d.max()), float((d == 0).mean())
        if maxd <= 1 and agree >= FOLD_AGREE_MIN:
            trace = [(S2, maxd, agree, wfI, wfQ, P)]
            tier = 1
            break
        trace.append((S2, maxd, round(agree, 5), wfI, wfQ, P))
    else:
        ok = [t for t in trace if t[1] <= 1]
        if not ok:
            raise ValueError("no S' <= 30 keeps the folded codes within 1 of the table")
        trace = [max(ok, key=lambda t: (t[2], -t[0]))]
        tier = 2
    S2, maxd, agree, wfI, wfQ, P = trace[0]
    W = int(max(np.abs(wfI).max(), np.abs(wfQ).max(), 1)).bit_length() + 1
    return dict(S2=S2, tier=tier, wfI=wfI, wfQ=wfQ, P=P, W=W, maxd=maxd, agree=agree)


# ---------------------------------------------------------------------------
# packing helper shared by the simulation harness
# ---------------------------------------------------------------------------
def pack_iq(i_samp, q_samp):
    """s_axis_tdata word: I=[13:0], Q=[31:18]."""
    m = (1 << SAMPLE_IN_W) - 1
    return ((int(q_samp) & m) << 18) | (int(i_samp) & m)
