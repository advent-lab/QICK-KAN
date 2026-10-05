#!/usr/bin/env python3
"""
tools/stats_ci.py - statistics helpers for reported fidelities. Pure
reporting code: it touches no cost code and changes no existing number.

  wilson_ci(k, n)              Wilson score interval for a proportion
  clopper_pearson_ci(k, n)     exact (conservative) alternative
  balanced_fidelity_ci(...)    F = 1 - (FPR + FNR)/2 with a Wilson interval on
                               the effective sample size (n_eff = F(1-F)/Var F)
  joint_fidelity_report(...)   per-qubit F + geomean from compact joint labels,
                               per-class counts, Wilson CIs, and a seeded
                               bootstrap CI of the geomean (resampling the
                               joint confusion matrix; shot-level resampling
                               with the cross-qubit correlation kept)
  mcnemar(b, c)                paired test on discordant counts (exact binomial
                               below 25 discordants and always reported)
  mcnemar_from_preds(...)      McNemar from two per-shot prediction vectors
  seed_spread(values)          mean / std (ddof 1) / min / max over seeds

Conventions match multiqubit.per_qubit_fidelity_from_joint exactly (bit k of
a compact joint label = layout_order[k]); the point estimates here are
asserted equal to that function's in joint_fidelity_report.

Self-test:  python tools/stats_ci.py
"""

import math

import numpy as np

Z95 = 1.959963984540054


def _z(alpha):
    if abs(alpha - 0.05) < 1e-12:
        return Z95
    from scipy.stats import norm
    return float(norm.ppf(1 - alpha / 2))


def wilson_ci(k, n, alpha=0.05):
    """Wilson score interval for k successes in n trials -> (lo, hi)."""
    if n <= 0:
        return (float("nan"), float("nan"))
    z = _z(alpha)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def clopper_pearson_ci(k, n, alpha=0.05):
    """Exact Clopper-Pearson interval -> (lo, hi)."""
    if n <= 0:
        return (float("nan"), float("nan"))
    from scipy.stats import beta
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return (lo, hi)


def balanced_fidelity_ci(tn, n0, tp, n1, alpha=0.05):
    """F = 1 - (FPR + FNR)/2 = (TNR + TPR)/2 with a Wilson interval on the
    effective sample size n_eff = F(1-F) / Var(F), Var(F) = (p0 q0/n0 +
    p1 q1/n1)/4. For balanced classes n_eff ~ n0 + n1 and this is the plain
    Wilson interval of the pooled accuracy. Returns (F, lo, hi, n_eff)."""
    p0 = tn / n0 if n0 else 0.0
    p1 = tp / n1 if n1 else 0.0
    f = 0.5 * (p0 + p1)
    var = 0.25 * ((p0 * (1 - p0) / n0 if n0 else 0.0) + (p1 * (1 - p1) / n1 if n1 else 0.0))
    if var <= 0 or f <= 0 or f >= 1:
        n_eff = float(n0 + n1)
    else:
        n_eff = f * (1 - f) / var
    lo, hi = wilson_ci(f * n_eff, n_eff, alpha)
    return f, lo, hi, n_eff


def _per_qubit_tables(joint_pred, joint_true, layout_order):
    pred = np.asarray(joint_pred, dtype=np.int64)
    true = np.asarray(joint_true, dtype=np.int64)
    out = []
    for k, q in enumerate(layout_order):
        p = (pred >> k) & 1
        t = (true >> k) & 1
        n0 = int((t == 0).sum())
        n1 = int((t == 1).sum())
        tn = int(((p == 0) & (t == 0)).sum())
        tp = int(((p == 1) & (t == 1)).sum())
        out.append((int(q), tn, n0, tp, n1))
    return out


def _fid_from_counts(tn, n0, tp, n1):
    # identical arithmetic to multiqubit.per_qubit_fidelity_from_joint
    fpr = (n0 - tn) / n0 if n0 > 0 else 0.0
    fnr = (n1 - tp) / n1 if n1 > 0 else 0.0
    return max(1e-6, 1.0 - 0.5 * (fpr + fnr))


def joint_fidelity_report(joint_pred, joint_true, layout_order, alpha=0.05,
                          n_boot=2000, boot_seed=20260928):  # fixed bootstrap seed
    """Per-qubit balanced fidelity + geomean with CIs. Returns a JSON-able dict:
      fidelity (geomean), per_qubit {q: F}, per_qubit_ci95 {q: [lo, hi]},
      class_counts {q: {n0, n1, tn, tp}}, n_shots, and for >1 qubit
      geomean_ci95_boot [lo, hi] (percentile bootstrap over shots, drawn as a
      multinomial on the joint confusion matrix). For 1 qubit the geomean IS
      the qubit's F and its CI is the Wilson one.
    """
    from multiqubit import per_qubit_fidelity_from_joint
    layout_order = [int(q) for q in layout_order]
    g_ref, pq_ref = per_qubit_fidelity_from_joint(np.asarray(joint_pred), np.asarray(joint_true), layout_order)
    tabs = _per_qubit_tables(joint_pred, joint_true, layout_order)
    per_q, ci, counts, fids = {}, {}, {}, []
    for q, tn, n0, tp, n1 in tabs:
        f = _fid_from_counts(tn, n0, tp, n1)
        _, lo, hi, n_eff = balanced_fidelity_ci(tn, n0, tp, n1, alpha)
        per_q[str(q)] = float(f)
        ci[str(q)] = [float(lo), float(hi)]
        counts[str(q)] = {"n0": n0, "n1": n1, "tn": tn, "tp": tp, "n_eff": round(float(n_eff), 1)}
        fids.append(f)
    g = float(np.exp(np.mean(np.log(np.asarray(fids)))))
    assert g == g_ref and all(per_q[str(q)] == v for q, v in pq_ref.items()), \
        "stats_ci arithmetic drifted from multiqubit.per_qubit_fidelity_from_joint"
    rep = {"fidelity": g, "per_qubit": per_q, "per_qubit_ci95": ci, "class_counts": counts,
           "n_shots": int(len(joint_true)), "ci_method": "Wilson on effective n (balanced F)"}
    nq = len(layout_order)
    if nq == 1:
        rep["fidelity_ci95"] = ci[str(layout_order[0])]
    elif n_boot:
        k = 1 << nq
        conf = np.bincount(np.asarray(joint_true, dtype=np.int64) * k + np.asarray(joint_pred, dtype=np.int64),
                           minlength=k * k).astype(np.float64)
        n = int(conf.sum())
        rng = np.random.default_rng(boot_seed)
        draws = rng.multinomial(n, conf / n, size=n_boot).reshape(n_boot, k, k)
        tr = np.arange(k)
        gs = np.empty(n_boot)
        for b in range(n_boot):
            m = draws[b]
            lf = 0.0
            for kk in range(nq):
                tb = (tr >> kk) & 1
                n0 = m[tb == 0].sum(); n1 = m[tb == 1].sum()
                tn = m[np.ix_(tb == 0, tb == 0)].sum(); tp = m[np.ix_(tb == 1, tb == 1)].sum()
                lf += math.log(_fid_from_counts(tn, n0, tp, n1))
            gs[b] = math.exp(lf / nq)
        rep["fidelity_ci95"] = [float(np.quantile(gs, alpha / 2)), float(np.quantile(gs, 1 - alpha / 2))]
        rep["ci_method"] += f"; geomean: percentile bootstrap, {n_boot} multinomial draws on the " \
                            f"joint confusion matrix, seed {boot_seed}"
    return rep


def mcnemar(b, c, exact_below=25):
    """Paired McNemar on discordant counts b (A right, B wrong) and c (A wrong,
    B right). Exact two-sided binomial p when b + c < exact_below (and always
    reported as p_exact); chi-square with continuity correction otherwise."""
    from scipy.stats import binomtest, chi2
    n = b + c
    p_exact = 1.0 if n == 0 else float(binomtest(min(b, c), n, 0.5).pvalue)
    if n == 0:
        stat, p_chi = 0.0, 1.0
    else:
        stat = (abs(b - c) - 1) ** 2 / n
        p_chi = float(chi2.sf(stat, 1))
    return {"b": int(b), "c": int(c), "n_discordant": int(n), "p_exact": p_exact,
            "chi2_cc": float(stat), "p_chi2_cc": p_chi,
            "p": p_exact if n < exact_below else p_chi,
            "method": "exact binomial" if n < exact_below else "chi2 with continuity correction"}


def mcnemar_from_preds(pred_a, pred_b, y, qubit_bit=None):
    """McNemar between two designs on the SAME shots. qubit_bit=None compares
    joint correctness; an int k compares correctness of bit k (one qubit)."""
    pa, pb, t = (np.asarray(x, dtype=np.int64) for x in (pred_a, pred_b, y))
    assert pa.shape == pb.shape == t.shape, "per-shot vectors must align (same shots, same order)"
    if qubit_bit is not None:
        pa, pb, t = (pa >> qubit_bit) & 1, (pb >> qubit_bit) & 1, (t >> qubit_bit) & 1
    ra, rb = pa == t, pb == t
    return mcnemar(int((ra & ~rb).sum()), int((~ra & rb).sum()))


def seed_spread(values):
    v = np.asarray(values, dtype=np.float64)
    return {"n": int(v.size), "mean": float(v.mean()), "std": float(v.std(ddof=1)) if v.size > 1 else 0.0,
            "min": float(v.min()), "max": float(v.max())}


def _selftest():
    # Wilson reference values (Newcombe 1998, Table I: 81/263 -> 0.2553..0.3662)
    lo, hi = wilson_ci(81, 263)
    assert abs(lo - 0.2553) < 5e-4 and abs(hi - 0.3662) < 5e-4, (lo, hi)
    lo, hi = clopper_pearson_ci(81, 263)
    assert lo < 0.2553 and hi > 0.3662
    # balanced F on balanced classes == Wilson of pooled accuracy (n_eff ~ n)
    f, lo, hi, ne = balanced_fidelity_ci(48000, 50000, 48300, 50000)
    assert abs(f - 0.963) < 1e-12 and abs(ne - 100000) / 100000 < 0.01
    # McNemar: symmetric discordance -> p = 1; strong asymmetry -> small p
    assert mcnemar(10, 10)["p"] == 1.0 and mcnemar(40, 5)["p"] < 1e-5
    # joint report agrees with multiqubit on random 2-qubit data
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    rng = np.random.default_rng(0)
    y = rng.integers(0, 4, 5000)
    p = np.where(rng.random(5000) < 0.9, y, rng.integers(0, 4, 5000))
    rep = joint_fidelity_report(p, y, [2, 1], n_boot=200)
    assert rep["fidelity_ci95"][0] < rep["fidelity"] < rep["fidelity_ci95"][1]
    print("stats_ci self-test PASS", rep["fidelity"], rep["fidelity_ci95"])


if __name__ == "__main__":
    _selftest()
