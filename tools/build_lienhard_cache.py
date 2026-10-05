#!/usr/bin/env python3
"""
tools/build_lienhard_cache.py - raw Lienhard five-qubit HDF5 -> the per-qubit
demodulated caches and joint label files the search reads.

Input (RAW_DIR): DRaw_C_Tr_v0.hdf5 (X_train (480000, 1000, 2) float64 I/Q,
y_train (480000,) int32) and DRaw_C_Te_v0.hdf5 (X_test (1120000, 1000, 2),
y_test). Raw label convention: bit (q - 1) of y holds qubit q's outcome.

Output (OUT):
  X_{train,test}_q{1..5}.npy             (N, 500, 2) int32, one stream per qubit
  y_{train,test}_joint_q5q4q3q2q1.npy    (N,) int32 compact joint labels
                                          (bit k = qubit [5,4,3,2,1][k])
  y_{train,test}_joint_q{q}.npy          (N,) int32 single-qubit labels
  demod_freqs.json                       the demodulation frequencies used

Demodulation: first 500 samples (1 us at 2 ns), I/Q rotation by
exp(-j 2 pi f n T), x64, clip to [-8192, 8191] (14-bit), int32.

Frequency rule (default, "stated IF"): every qubit is demodulated at its
stated intermediate frequency (Lienhard et al., Table IV), in this dataset's
sign convention: Q1 +65, Q2 +26, Q3 -24, Q4 -70, Q5 -127 MHz. This is the cache
the current designs were searched and trained on.
--measured_if: stated IF plus the residual frequency measured on the FIT split
only (de_common.train_val_indices(N, 0.15, 1234)): the steady-state phase slope
(samples 150-500, 300-1000 ns) of the class-mean difference mu0 - mu1 of the
nominally demodulated trace. Validation and test shots are never used.
--if_mhz "f1,f2,f3,f4,f5" demodulates at fixed frequencies instead.

usage: python tools/build_lienhard_cache.py [--raw_dir DIR] [--out DIR] [--measured_if | --if_mhz LIST]
"""
import argparse, json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qk_config  # noqa: E402

NOMINAL = {1: 65.0, 2: 26.0, 3: -24.0, 4: -70.0, 5: -127.0}
LAYOUT = [5, 4, 3, 2, 1]
T_NS, L = 2.0, 500
DEFAULT_RAW = os.path.join(qk_config.DATA_ROOT, "raw", "lienhard")


def demod(X, f_mhz):
    """Rotate (N, T, 2) I/Q by exp(-j 2 pi f n T), x64, clip to 14 bits, int32."""
    n = np.arange(X.shape[1], dtype=np.float64); ph = -2.0 * np.pi * f_mhz * 1e6 * T_NS * 1e-9 * n
    c, s = np.cos(ph), np.sin(ph)
    I, Q = X[:, :, 0].astype(np.float64), X[:, :, 1].astype(np.float64)
    r = np.stack([I * c - Q * s, I * s + Q * c], -1) * 64.0
    return np.clip(r, -8192, 8191).astype(np.int32)


def residual_mhz(dmu_complex):
    """steady-state phase slope (MHz) of a complex mean-difference trace, samples 150-500 (300-1000 ns)."""
    t = np.arange(len(dmu_complex)) * T_NS * 1e-9; sel = slice(150, len(dmu_complex))
    return float(np.polyfit(t[sel], np.unwrap(np.angle(dmu_complex[sel])), 1)[0] / (2 * np.pi) / 1e6)


def measure_if(Xtr, ytr):
    """Per-qubit measured IF (nominal + fit-split residual), as written to demod_freqs.json."""
    import de_common
    fit, _ = de_common.train_val_indices(len(ytr), 0.15, 1234)
    freqs = {}
    n = np.arange(L, dtype=np.float64)
    for q, f0 in NOMINAL.items():
        b = (ytr[fit] >> (q - 1)) & 1
        z = Xtr[fit][:, :, 0] + 1j * Xtr[fit][:, :, 1]
        dmu = (z[b == 0].mean(0) - z[b == 1].mean(0)) * np.exp(-2j * np.pi * f0 * 1e6 * T_NS * 1e-9 * n)
        r1 = residual_mhz(dmu)
        f1 = f0 + r1
        r2 = residual_mhz(dmu * np.exp(-2j * np.pi * r1 * 1e6 * T_NS * 1e-9 * n))      # check: ~0 after correction
        freqs[q] = dict(nominal_mhz=f0, residual_mhz=round(r1, 4), measured_mhz=round(f1, 4), residual_after_mhz=round(r2, 5))
        print(f"Q{q}: nominal {f0:+.3f}  residual {r1:+.4f}  -> {f1:+.4f} MHz (check {r2:+.5f})", flush=True)
    return freqs


def joint_labels(y_raw):
    """Raw 5-qubit labels -> compact joint labels (bit k = LAYOUT[k]), int32."""
    from multiqubit import extract_qubit_labels_multi, pack_compact_joint
    return pack_compact_joint(extract_qubit_labels_multi(y_raw, LAYOUT), LAYOUT).astype(np.int32)


def build_labels(raw_dir, out):
    """Joint and single-qubit label files for both splits."""
    import h5py
    from multiqubit import joint_to_per_qubit
    tag = "".join(f"q{q}" for q in LAYOUT)
    os.makedirs(out, exist_ok=True)
    for split, fname, key in (("train", "DRaw_C_Tr_v0.hdf5", "y_train"), ("test", "DRaw_C_Te_v0.hdf5", "y_test")):
        with h5py.File(os.path.join(raw_dir, fname), "r") as h:
            joint = joint_labels(h[key][:])
        np.save(os.path.join(out, f"y_{split}_joint_{tag}.npy"), joint)
        bits = joint_to_per_qubit(joint, LAYOUT)
        for k, q in enumerate(LAYOUT):
            np.save(os.path.join(out, f"y_{split}_joint_q{q}.npy"), bits[:, k].astype(np.int32))
        print(f"{split}: {len(joint)} labels -> y_{split}_joint_{tag}.npy + per-qubit files", flush=True)


def build(out=qk_config.LIENHARD_CACHE, raw_dir=DEFAULT_RAW, if_mhz=None, measured_if=False):
    """Write the full cache (X, labels, demod_freqs.json) into `out`.
    Frequencies: stated IFs (default), measured IFs (measured_if=True) or `if_mhz` (Q1..Q5)."""
    assert not (measured_if and if_mhz is not None), "measured_if and if_mhz are exclusive"
    import h5py
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    with h5py.File(os.path.join(raw_dir, "DRaw_C_Tr_v0.hdf5"), "r") as h:
        Xtr = h["X_train"][:, :L, :]; ytr = h["y_train"][:]
    print(f"train loaded {Xtr.shape} in {time.time() - t0:.0f}s", flush=True)
    if measured_if:
        freqs = measure_if(Xtr, ytr)
        rule = "nominal |IF| (Lienhard Table IV, dataset sign) + fit-split phase slope of mu0-mu1, 300-1000 ns"
    elif if_mhz is not None:
        freqs = {q: dict(measured_mhz=float(f)) for q, f in zip(sorted(NOMINAL), if_mhz)}
        rule = "fixed IF (--if_mhz)"
    else:
        # measured_mhz = the frequency each stream is demodulated at below
        freqs = {q: dict(stated_mhz=f0, measured_mhz=f0) for q, f0 in NOMINAL.items()}
        for q, f0 in NOMINAL.items():
            print(f"Q{q}: stated {f0:+.3f} MHz", flush=True)
        rule = "stated IF (Lienhard Table IV, dataset sign), no residual"
    json.dump({"rule": rule,
               "fit_split": f"de_common.train_val_indices({len(ytr)}, 0.15, 1234)", "freqs": freqs,
               "scaling": "x64, clip [-8192, 8191], int32, first 500 samples",
               "built": time.strftime("%Y-%m-%d %H:%M %Z")}, open(f"{out}/demod_freqs.json", "w"), indent=1)
    for q in NOMINAL:
        np.save(f"{out}/X_train_q{q}.npy", demod(Xtr, freqs[q]["measured_mhz"]))
    print(f"train cache written ({time.time() - t0:.0f}s)", flush=True)
    del Xtr
    with h5py.File(os.path.join(raw_dir, "DRaw_C_Te_v0.hdf5"), "r") as h:
        N = h["X_test"].shape[0]
        outs = {q: np.lib.format.open_memmap(f"{out}/X_test_q{q}.npy", mode="w+", dtype=np.int32, shape=(N, L, 2)) for q in NOMINAL}
        for i in range(0, N, 100000):
            X = h["X_test"][i:i + 100000, :L, :]
            for q in NOMINAL:
                outs[q][i:i + len(X)] = demod(X, freqs[q]["measured_mhz"])
            print(f"test rows {i + len(X)}/{N} ({time.time() - t0:.0f}s)", flush=True)
        for o in outs.values():
            o.flush()
    build_labels(raw_dir, out)
    print("done", round(time.time() - t0, 1), flush=True)
    return freqs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw_dir", default=DEFAULT_RAW, help="directory with DRaw_C_{Tr,Te}_v0.hdf5")
    ap.add_argument("--out", default=qk_config.LIENHARD_CACHE)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--measured_if", action="store_true",
                   help="stated IF + the residual measured on the fit split (default: stated IF only)")
    g.add_argument("--if_mhz", default=None, help="fixed IFs for Q1..Q5, comma-separated (MHz)")
    ap.add_argument("--labels_only", action="store_true", help="write only the label files")
    a = ap.parse_args(argv)
    if a.labels_only:
        return build_labels(a.raw_dir, a.out)
    if_mhz = None if a.if_mhz is None else [float(x) for x in a.if_mhz.split(",")]
    if if_mhz is not None and len(if_mhz) != 5:
        ap.error("--if_mhz needs five values (Q1..Q5)")
    return build(a.out, a.raw_dir, if_mhz, a.measured_if)


if __name__ == "__main__":
    main()
