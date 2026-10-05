#!/usr/bin/env python3
"""
tools/price_tree.py - price an emitted tree using the search cost model:
KAN area features from the tree's truth tables (kanele_core.kan_final_features),
the fold through the search path (tools/fold_from_ckpt.search_fold:
kanele_core.fold_groups on the fit-split calibration shots), and
kanele_core.compute_cost with measured_predictors().

Exits non-zero unless:
  - the search fold equals the emitted fold per group (S', W', tier),
  - the priced MF features (ACCW, MROMC, MTRANS) equal the written .mem ROMs,
  - the priced decision cycles equal the manifest's decision_latency_cycles.
Writes the prediction (LUT / DSP / period / timing / cycles) as JSON.

One tree per process:
  python tools/price_tree.py TREE --json OUT.json
"""

import os
import re
import sys
import json
import argparse
import collections

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))


def kan_act_per_layer(mem_dir):
    """Active edge ROMs per KAN layer, counted from the emitted lut_<l>_*.mem files."""
    cnt = collections.Counter()
    for f in os.listdir(mem_dir):
        m = re.match(r"lut_(\d+)_", f)
        if m:
            cnt[int(m.group(1))] += 1
    return [cnt[k] for k in sorted(cnt)]


def mf_mem_features(path, W):
    """MROMC/MTRANS from an emitted weight .mem (binary words, interleaved I/Q) via the SAME
    kanele_core.mf_rom_features the search runs on the fold's (wfI, wfQ)."""
    import numpy as np
    import kanele_core as K
    words = [ln.strip() for ln in open(path) if ln.strip() and not ln.startswith("//")]
    assert all(len(w) == W for w in words), path
    v = np.array([int(w, 2) for w in words], dtype=np.int64)
    s = np.where(v >= 1 << (W - 1), v - (1 << W), v)
    return K.mf_rom_features(s[0::2], s[1::2], W)


def price(tree, json_out):
    """Price one emitted tree; returns the prediction dict (its
    "checks_failed" list is empty when every check passes)."""
    tree = os.path.realpath(tree)
    man = json.load(open(os.path.join(tree, "manifest.json")))
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["DE_MQ_LAYOUT"] = " ".join(str(q) for q in man["layout"])
    import qk_config
    os.environ["DE_MQ_DEMOD_CACHE"] = qk_config.resolve_cache(man["data"]["demod_cache"])
    os.environ["DE_MQ_LABEL_CACHE"] = qk_config.resolve_cache(man["data"]["label_cache"])
    os.environ["DE_MQ_WINDOW_END"] = str(man["preproc"]["sig_start"] + man["preproc"]["sig_length"])
    os.environ["DE_MQ_COST_MODEL"] = "measured"
    os.environ.setdefault("KANELE_NO_GPU_CLEANUP", "1")

    import kanele_core as K
    import de_kanele_multiqubit as mq
    from fold_from_ckpt import load_model, search_fold

    nq = len(man["layout"])
    mq.worker_init(n_gpus=0)
    model, ck = load_model(man)
    groups, _ = search_fold(mq, man, model)

    fails = []
    mine = [(int(fo["S2"]), int(fo["W"]), int(fo["tier"])) for fo in groups]
    built = [(int(g["S2"]), int(g["weight_w"]), int(g["fold_tier"])) for g in man["groups"]]
    if mine != built:
        fails.append(f"search fold {mine} != emitted fold {built}")
    for g, fo in zip(man["groups"], groups):
        mf = mf_mem_features(os.path.join(tree, "preproc", g["module"] + "_weights.mem"), int(g["weight_w"]))
        if (int(g["acc_w"]), mf["MROMC"], mf["MTRANS"]) != (fo["acc_w"], fo["MROMC"], fo["MTRANS"]):
            fails.append(f"{g['module']}: priced MF features {(fo['acc_w'], fo['MROMC'], fo['MTRANS'])} != "
                         f"built {(int(g['acc_w']), mf['MROMC'], mf['MTRANS'])}")

    L_ = [int(x) for x in man["kan_layers"]]; bw_ = [int(x) for x in man["kan_layers_bitwidth"]]
    tt = json.load(open(os.path.join(tree, "kan", "truth_tables.json")))
    act = kan_act_per_layer(os.path.join(tree, "kan", "firmware", "mem"))
    vfid = man.get(f"{man['verify_split']}_fidelity", {}).get("folded_path")
    # per-layer max ACTIVE fan-in from the tree's own truth tables (the search
    # prices cycles with it; without it compute_cost falls back to the dense
    # fan-in, an upper bound that differs once pruning thins a layer)
    fan = [[0] * L_[l + 1] for l in range(len(L_) - 1)]
    for key, t in tt.items():
        if t["acive"]:
            l, _, o = (int(x) for x in key.split("_"))
            fan[l][o] += 1
    max_fan = [max(f_) for f_ in fan]
    res = dict(fidelity=float(vfid), preproc=man["preproc"],
               kan_stats=dict(layers=L_, layers_bitwidth=bw_, active_edges=act, max_fan_in=max_fan,
                              grid_size=ck["kan_config"]["grid_size"], spline_order=ck["kan_config"]["spline_order"],
                              area_features=K.kan_final_features(L_, bw_, tt, ck["kan_config"]["grid_size"],
                                                                 ck["kan_config"]["spline_order"])),
               fold=K.fold_result(groups, nq))
    cost, info = K.compute_cost(res, (0.8, 0.1, 0.1), K.measured_predictors(), realization="folded", n_qubits=nq,
                                window_end=man["preproc"]["sig_start"] + man["preproc"]["sig_length"],
                                t_s_ns=2.0, latency_target_ns=K.latency_target_ns(nq))
    dec = int(man["decision_latency_cycles"]["mq_folded"])
    if int(info["cycles_total"]) != dec:
        fails.append(f"priced cycles {info['cycles_total']} != built {dec}")
    out = {"tree": tree, "checkpoint": man["checkpoint"], "layout": man["layout"],
           "val_fidelity_folded": vfid, "cost": cost,
           "pred_total_lut": info["total_LUTs"], "pred_kan_lut": info["total_LUTs_kan"],
           "pred_mf_lut": info["total_LUTs_extractor"], "pred_dsp": info["total_DSPs_extractor"],
           "pred_period_ns": info["predicted_period_ns"], "pred_meets_307": bool(info["meets_timing_qick"]),
           "cycles": int(info["cycles_total"]), "decision_latency_ns_at_307": info["decision_latency_ns"],
           "argmax_option": info["argmax_option"], "active_edges": act,
           "fold": [dict(module=g["module"], S2=s, W=w, tier=t) for g, (s, w, t) in zip(man["groups"], mine)],
           "checks_failed": fails}
    json.dump(out, open(json_out, "w"), indent=1, default=float)
    print(json.dumps({k: out[k] for k in ("pred_total_lut", "pred_kan_lut", "pred_mf_lut", "pred_dsp",
                                          "pred_period_ns", "pred_meets_307", "cycles", "argmax_option")}, default=float))
    for f in fails:
        print("FAIL", f)
    print("ALL PASS" if not fails else f"{len(fails)} FAIL(S)")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("tree")
    ap.add_argument("--json", required=True)
    args = ap.parse_args(argv)
    out = price(args.tree, args.json)
    sys.exit(1 if out["checks_failed"] else 0)


if __name__ == "__main__":
    main()
