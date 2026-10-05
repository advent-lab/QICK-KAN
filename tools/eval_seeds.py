#!/usr/bin/env python3
"""
tools/eval_seeds.py - test-split evaluation of every seed retrain of one design
(CKPT_DIR/winner_s*.pt, as written by scripts/retrain.sh) and a summary over
seeds: mean and standard deviation (ddof 1) of the geomean fidelity, per-qubit
means, and F4Q (geomean without Q2) for the full five-qubit layout.

Each checkpoint goes through tools/eval_test.run (same safety checks, same
hardware-encoding path); checkpoints that already have a <stem>_test.json are
not re-evaluated unless --force. Writes CKPT_DIR/test_summary.json.

  python tools/eval_seeds.py CKPT_DIR [--device cpu] [--force]

All checkpoints of one directory must share layout and dataset (one search
module per process).
"""
import os
import sys
import glob
import json
import argparse

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))


def run(ckpt_dir, pattern="winner_s*.pt", device="cpu", force=False, preds=False):
    import eval_test
    ckpts = sorted(glob.glob(os.path.join(ckpt_dir, pattern)))
    if not ckpts:
        raise SystemExit(f"no checkpoints matching {pattern} in {ckpt_dir}")
    rows = {}
    for ck in ckpts:
        stem = os.path.splitext(os.path.basename(ck))[0]
        res_path = os.path.splitext(ck)[0] + "_test.json"
        if os.path.exists(res_path) and not force:
            rows[stem] = json.load(open(res_path))
        else:
            rows[stem] = eval_test.run(ck, device=device, out=res_path, preds=preds)
    F = np.array([v["fidelity"] for v in rows.values()])
    pq = {}
    for v in rows.values():
        for q, x in v["per_qubit"].items():
            pq.setdefault(str(q), []).append(x)
    out = {"ckpt_dir": os.path.abspath(ckpt_dir), "n_seeds": len(F), "checkpoints": list(rows),
           "test_F_mean": float(F.mean()), "test_F_sd": float(F.std(ddof=1)) if len(F) > 1 else 0.0,
           "per_qubit_mean": {q: float(np.mean(x)) for q, x in pq.items()},
           "per_seed": {k: {"F": v["fidelity"], "per_qubit": v["per_qubit"],
                            "fidelity_ci95": v.get("fidelity_ci95")} for k, v in rows.items()}}
    if set(pq) == {"5", "4", "3", "2", "1"}:
        f4 = [np.prod([v["per_qubit"][q] for q in ("1", "3", "4", "5")]) ** 0.25 for v in rows.values()]
        out["test_F4Q_mean"] = float(np.mean(f4))
        out["test_F4Q_sd"] = float(np.std(f4, ddof=1)) if len(f4) > 1 else 0.0
    path = os.path.join(ckpt_dir, "test_summary.json")
    json.dump(out, open(path, "w"), indent=1)
    msg = f"F {out['test_F_mean']:.5f} ± {out['test_F_sd']:.5f} over {out['n_seeds']} seeds"
    if "test_F4Q_mean" in out:
        msg += f"; F4Q {out['test_F4Q_mean']:.5f} ± {out['test_F4Q_sd']:.5f}"
    print(f"[eval_seeds] {ckpt_dir}: {msg} -> {path}", flush=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt_dir")
    ap.add_argument("--pattern", default="winner_s*.pt")
    ap.add_argument("--device", default="cpu", help="cpu | cuda | cuda:N")
    ap.add_argument("--force", action="store_true", help="re-evaluate checkpoints that have a _test.json")
    ap.add_argument("--preds", action="store_true", help="also save per-shot predictions")
    a = ap.parse_args(argv)
    return run(a.ckpt_dir, a.pattern, a.device, a.force, a.preds)


if __name__ == "__main__":
    main()
