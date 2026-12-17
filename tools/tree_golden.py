#!/usr/bin/env python3
"""Bit-exact integer model of an emitted design, built from the tree alone.

Reads the folded matched-filter weights (preproc/*_weights.mem), the fold
constants (manifest.json) and the KAN truth tables (kan/truth_tables.json),
so it needs no checkpoint and no dataset.

  tools/tree_golden.py TREE --check            recompute the tree's golden vectors from its raw stimuli
  tools/tree_golden.py TREE --synthesize [N]   replace the stimuli with N synthetic traces (default 200)

--synthesize rewrites sim/golden_vectors.npz and kan/firmware/sim/vectors_{in,out}.txt.
The synthetic traces hold a random level per filter window and quadrature, scaled so the
codes cover the whole code range, plus noise. They exercise the same arithmetic as
measured traces but carry no readout data, so a tree can be shared without its dataset.
"""

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rtl"))
from golden import golden_folded_mf, SAMPLE_IN_W   # noqa: E402

SMAX = (1 << (SAMPLE_IN_W - 1)) - 1


def read_mem(path, width):
    words = [ln.strip() for ln in open(path) if ln.strip() and not ln.startswith("//")]
    v = np.array([int(w, 2) for w in words], dtype=np.int64)
    v = np.where(v >= 1 << (width - 1), v - (1 << width), v)
    return v[0::2], v[1::2]


def load(tree):
    man = json.load(open(os.path.join(tree, "manifest.json")))
    groups = []
    for g in man["groups"]:
        wI, wQ = read_mem(os.path.join(tree, "preproc", g["module"] + "_weights.mem"), int(g["weight_w"]))
        groups.append(dict(k=man["layout"].index(g["q"]), f0=g["f0"], f1=g["f1"], nf=g["nf"], s_m=g["s_m"],
                           S2=g["S2"], n_used=g["n_used"], P=np.asarray(g["preloads"], dtype=np.int64),
                           wI=wI, wQ=wQ))
    tt = json.load(open(os.path.join(tree, "kan", "truth_tables.json")))
    sizes, bws = man["kan_layers"], man["kan_layers_bitwidth"]
    tables = []
    for i in range(len(sizes) - 1):
        n_states = len(tt[f"{i}_0_0"]["values_int"])
        vals = np.zeros((sizes[i], sizes[i + 1], n_states), dtype=np.int64)
        for j in range(sizes[i]):
            for k in range(sizes[i + 1]):
                e = tt[f"{i}_{j}_{k}"]
                if e["acive"] == 1:
                    vals[j, k] = np.asarray(e["values_int"], dtype=np.int64)
        b = bws[i + 1]
        tables.append(dict(vals=vals, clamp=(-(1 << (b - 1)), (1 << (b - 1)) - 1), in_bits=bws[i]))
    return man, groups, tables


def mf_codes(man, groups, raw):
    """raw (n, nq, flen, 2) -> folded codes (n, F)."""
    b = man["kan_layers_bitwidth"][0]
    F = max(g["f1"] for g in groups)
    codes = np.zeros((raw.shape[0], F), dtype=np.int64)
    for g in groups:
        X = raw[:, g["k"], :g["n_used"], :].astype(np.int64)
        codes[:, g["f0"]:g["f1"]] = golden_folded_mf(X, g["s_m"], g["wI"], g["wQ"], g["P"], g["S2"], b, g["nf"])
    return codes


def kan_forward(tables, codes):
    x = np.asarray(codes, dtype=np.int64)
    for li, T in enumerate(tables):
        if li > 0:
            x = x + (1 << (T["in_bits"] - 1))
        acc = np.zeros((x.shape[0], T["vals"].shape[1]), dtype=np.int64)
        for j in range(T["vals"].shape[0]):
            acc += T["vals"][j][:, x[:, j]].T
        x = np.clip(acc, *T["clamp"])
    return x


def synth_raw(man, groups, n, rng):
    """Per shot, a level per (window, quadrature) chosen so the folded code is uniform over its range."""
    nq, flen = len(man["layout"]), int(man["window_samples"])
    b = man["kan_layers_bitwidth"][0]
    raw = np.rint(rng.normal(0.0, 16.0, size=(n, nq, flen, 2))).astype(np.int64)
    for g in groups:
        spw = g["n_used"] // g["nf"]
        for c, w in enumerate((g["wI"], g["wQ"])):
            for f in range(g["nf"]):
                s0, e0 = f * spw, (f + 1) * spw
                sgn = np.sign(w[s0:e0])
                target = rng.uniform(-0.5, (1 << b) + 0.5, size=n)            # code to aim for
                acc = (target * (1 << g["S2"])) - g["P"][c * g["nf"] + f]    # sum (x >> s_m) w needed
                level = np.clip(acc * (1 << g["s_m"]) / max(np.abs(w[s0:e0]).sum(), 1), -SMAX, SMAX)
                raw[:, g["k"], s0:e0, c] += np.rint(level[:, None] * sgn[None, :]).astype(np.int64)
    return np.clip(raw, -SMAX - 1, SMAX)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--synthesize", nargs="?", type=int, const=200, default=None, metavar="N")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    tree = os.path.realpath(a.tree)
    man, groups, tables = load(tree)
    gpath = os.path.join(tree, "sim", "golden_vectors.npz")

    if a.check:
        g = np.load(gpath)
        codes = mf_codes(man, groups, g["raw"])
        outs = kan_forward(tables, codes)
        ok = (np.array_equal(codes, g["codes_folded"]) and np.array_equal(outs, g["kan_out_int_folded"])
              and np.array_equal(outs.argmax(axis=1), g["pred_state_folded"]))
        print(f"{'PASS' if ok else 'FAIL'} {os.path.basename(tree)}: tree model vs golden vectors "
              f"({len(codes)} shots)")
        sys.exit(0 if ok else 1)

    if a.synthesize is not None:
        rng = np.random.default_rng(a.seed)
        raw = synth_raw(man, groups, a.synthesize, rng)
        codes = mf_codes(man, groups, raw)
        outs = kan_forward(tables, codes)
        preds = outs.argmax(axis=1)
        np.savez_compressed(gpath, raw=raw.astype(np.int32), codes_folded=codes, kan_out_int_folded=outs,
                            pred_state_folded=preds, layout=np.asarray(man["layout"]))
        sim = os.path.join(tree, "kan", "firmware", "sim")
        with open(os.path.join(sim, "vectors_in.txt"), "w") as f:
            f.writelines(" ".join(str(int(v)) for v in r) + "\n" for r in codes)
        with open(os.path.join(sim, "vectors_out.txt"), "w") as f:
            f.writelines(" ".join(str(int(v)) for v in r) + "\n" for r in outs)
        b = man["kan_layers_bitwidth"][0]
        cover = float(np.mean([len(np.unique(codes[:, j])) / (1 << b) for j in range(codes.shape[1])]))
        print(f"{os.path.basename(tree)}: {a.synthesize} synthetic shots; code coverage {cover * 100:.0f}% "
              f"per feature, {len(np.unique(preds))} of {outs.shape[1]} classes decided")
        return

    ap.error("give --check or --synthesize")


if __name__ == "__main__":
    main()
