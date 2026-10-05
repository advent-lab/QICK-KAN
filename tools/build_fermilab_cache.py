#!/usr/bin/env python3
"""Build the Fermilab QICK single-qubit cache. --download fetches the raw arrays from Zenodo
(Du, doi:10.5281/zenodo.14427490, CC-BY-4.0) into --qick_dir first."""

import os
import sys
import argparse

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qk_config  # noqa: E402

QICK_DIR = os.path.join(qk_config.DATA_ROOT, "raw", "fermilab")
FILES = {
    "train": ("0528_X_train_0_770.npy", (90, 2, 5000, 770, 2)),
    "test": ("0528_X_test_0_770.npy", (10, 2, 5000, 770, 2)),
}
ZENODO = "https://zenodo.org/api/records/14427490/files/{}/content"
MD5 = {"0528_X_train_0_770.npy": "44a2e9d9d28284f257e18578ac6c3af4",
       "0528_X_test_0_770.npy": "1616ed987b5bbb279cbe25d23f0e4b09"}


def download(qick_dir, md5=MD5):
    import hashlib
    import shutil
    import urllib.request
    os.makedirs(qick_dir, exist_ok=True)
    for name, want in md5.items():
        path = os.path.join(qick_dir, name)
        if not os.path.exists(path):
            print(f"[PREP] downloading {name}", flush=True)
            with urllib.request.urlopen(ZENODO.format(name)) as r, open(path + ".part", "wb") as f:
                shutil.copyfileobj(r, f, 1 << 24)
            os.replace(path + ".part", path)
        h = hashlib.md5()
        with open(path, "rb") as f:
            for b in iter(lambda: f.read(1 << 24), b""):
                h.update(b)
        if h.hexdigest() != want:
            raise SystemExit(f"{path}: md5 {h.hexdigest()} != {want}")


def convert(split, qick_dir, out_dir, max_time_bins, chunk=100000):
    x_name, shape = FILES[split]
    n_rows = shape[0] * shape[1] * shape[2]
    T = int(max_time_bins)

    X = np.load(os.path.join(qick_dir, x_name), mmap_mode="r").reshape(shape)

    # Row order (sample, state, shot) == X.reshape(-1, T, 2); labels are the
    # STATE AXIS index.
    X_flat = X.reshape(n_rows, shape[3], 2)
    y_out = np.tile(np.repeat(np.array([0, 1], dtype=np.int32), shape[2]),
                    shape[0])

    out = np.empty((n_rows, T, 2), dtype=np.int32)
    frac_max = 0.0
    for s in range(0, n_rows, chunk):
        e = min(s + chunk, n_rows)
        blk = np.asarray(X_flat[s:e, :T, :], dtype=np.float64)
        frac_max = max(frac_max, float(np.abs(blk - np.round(blk)).max()))
        out[s:e] = blk.astype(np.int32)   # plain cast
    if frac_max > 1e-6:
        print(f"[PREP] WARNING: {split} not integer-valued (max frac dev {frac_max:.3g}); astype-truncated.")

    tag = "train" if split == "train" else "test"
    np.save(os.path.join(out_dir, f"X_{tag}_q1.npy"), out)
    np.save(os.path.join(out_dir, f"y_{tag}_joint_q1.npy"), y_out)
    counts = np.bincount(y_out, minlength=2)
    print(f"[PREP] {split}: X {out.shape} int32 range [{out.min()}, {out.max()}], "
          f"labels g/e = {counts[0]}/{counts[1]}")


def build(qick_dir=QICK_DIR, out_dir=qk_config.FERMILAB_CACHE, max_time_bins=750):
    os.makedirs(out_dir, exist_ok=True)
    done = all(os.path.exists(os.path.join(out_dir, f))
               for f in ("X_train_q1.npy", "y_train_joint_q1.npy",
                         "X_test_q1.npy", "y_test_joint_q1.npy"))
    if done:
        print(f"[PREP] Cache already present in {out_dir}.")
        return
    for split in ("train", "test"):
        convert(split, qick_dir, out_dir, max_time_bins)
    print(f"[PREP] Done -> {out_dir}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--qick_dir", type=str, default=QICK_DIR)
    ap.add_argument("--out_dir", type=str, default=qk_config.FERMILAB_CACHE)
    ap.add_argument("--max_time_bins", type=int, default=750)
    ap.add_argument("--download", action="store_true", help="fetch the raw arrays from Zenodo first")
    args = ap.parse_args(argv)
    if args.download:
        download(args.qick_dir)
    build(args.qick_dir, args.out_dir, args.max_time_bins)


if __name__ == "__main__":
    main()
