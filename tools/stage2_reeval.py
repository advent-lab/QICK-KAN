#!/usr/bin/env python3
"""
tools/stage2_reeval.py - stage 2 of the two-fidelity search.

Takes the k best distinct designs of a finished search's final population (by
the stage-1 cost stored in checkpoint.pkl; distinct = different decoded
preprocessor + KAN config, not just different gene vectors), retrains each at
full budget (25 epochs, all fit rows, batch 512, LR 1e-3, DataLoader), and
prices it with the same objective on the validation split. The stage-2 winner
is the lowest full-budget cost. Writes RUN_DIR/stage2.json.

The run's dataset / layout / window / cost settings are taken from its
manifest, and the tool refuses to run if the stage-1 KANELE_* training env is
set (it applies to stage 1 only).

Devices: pass --devices (cpu or GPU ids) or set CUDA_VISIBLE_DEVICES
explicitly ('' = CPU); the tool refuses to guess.

  python tools/stage2_reeval.py <run_dir> --k 10 --jobs 10 --devices 0,1,2,3

--smoke_epochs / --smoke_subsample run a reduced-budget test and write
stage2_smoke.json instead (not a final stage-2 result).
"""

import os
import sys
import json
import time
import pickle
import argparse
import datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

FULL_EPOCHS, FULL_SUBSAMPLE = 25, 0
EVAL_SEED_BASE = 10_000                      # eval seed of candidate i = 10_000 + i
STAGE1_ENV = ("KANELE_BATCH", "KANELE_LR", "KANELE_GPU_LOOP")


def setup_env(cfg):
    """Mirror the search's run-mode globals into the env BEFORE importing the
    search module (its globals and the loky workers read them at import)."""
    env = {"DE_MQ_LAYOUT": " ".join(str(q) for q in cfg["layout"]),
           "DE_MQ_DEMOD_CACHE": cfg["demod_cache"], "DE_MQ_LABEL_CACHE": cfg["label_cache"],
           "DE_MQ_WINDOW_END": cfg["window_end"], "DE_MQ_COST_MODEL": cfg["cost_model"],
           "DE_MQ_VAL_FRAC": cfg["val_frac"], "DE_MQ_VAL_SEED": cfg["val_seed"],
           "DE_MQ_REALIZATION": cfg["realization"], "DE_MQ_TS_NS": cfg["ts_ns"],
           "DE_KAN_N_ADD": cfg["n_add"], "DE_KAN_LUT_MODEL": cfg["kan_lut_model"],
           "DE_MQ_EPOCHS": FULL_EPOCHS, "DE_MQ_SUBSAMPLE": FULL_SUBSAMPLE}
    for k, v in env.items():
        os.environ[k] = str(v)
    os.environ.setdefault("KANELE_NO_GPU_CLEANUP", "1")


def run(run_dir, k=10, jobs=10, devices=None, allow_unfinished=False,
        smoke_epochs=None, smoke_subsample=None):
    """Stage 2 on one search run directory; returns the stage2.json dict.
    devices: None (use CUDA_VISIBLE_DEVICES, which must be set), 'cpu', or
    comma-separated GPU ids. Call in a fresh process: the search module binds
    the run's layout and caches at import."""
    smoke = smoke_epochs is not None or smoke_subsample is not None
    if devices is not None:
        os.environ["CUDA_VISIBLE_DEVICES"] = "" if devices.strip().lower() == "cpu" else devices
    if "CUDA_VISIBLE_DEVICES" not in os.environ:
        raise SystemExit("refused: pass --devices or set CUDA_VISIBLE_DEVICES explicitly ('' = CPU)")
    set_env = [k_ for k_ in STAGE1_ENV if k_ in os.environ]
    if set_env:
        raise SystemExit(f"refused: {set_env} set; the KANELE_* recipe is stage 1 only; stage 2 "
                         f"trains at the full-budget defaults (batch 512, LR 1e-3, DataLoader)")
    run_dir = os.path.abspath(run_dir)
    with open(os.path.join(run_dir, "manifest.json")) as f:
        manifest = json.load(f)
    cfg = manifest["config"]
    finished = os.path.exists(os.path.join(run_dir, "best_config.json"))
    if not finished and not allow_unfinished:
        raise SystemExit(f"refused: {run_dir} has no best_config.json (search not finished); "
                         f"--allow_unfinished uses its last checkpointed population")
    setup_env(cfg)

    import numpy as np
    from joblib import Parallel, delayed
    import de_kanele_multiqubit as mq
    import kanele_core as K
    import train_kanele as TK
    import de_common

    assert TK._BATCH_SIZE == 512 and abs(TK._LR - 1e-3) < 1e-12 and not TK._GPU_LOOP, \
        "stage 2 must train at the full-budget defaults"
    assert mq.VECTOR_LEN == cfg["vector_len"], (mq.VECTOR_LEN, cfg["vector_len"])
    if "latency_target_ns" in cfg:
        assert abs(mq.LATENCY_TARGET_NS - float(cfg["latency_target_ns"])) < 1e-9
    weights = tuple(float(x) for x in str(cfg["weights"]).split(","))

    with open(os.path.join(run_dir, de_common.CKPT_NAME), "rb") as f:
        state = pickle.load(f)
    pop, pop_info = state["pop"], state["pop_info"]

    # stage-1 ranking of the final population; distinct decoded designs only
    order = sorted((i for i in range(len(pop))
                    if pop_info[i][0] is not None and np.isfinite(pop_info[i][0])),
                   key=lambda i: pop_info[i][0])
    picked, seen = [], set()
    for i in order:
        pre, kan = mq.decode_vector(np.asarray(pop[i], dtype=float))
        key = json.dumps([pre, kan], sort_keys=True, default=str)
        if key in seen:
            continue
        seen.add(key)
        picked.append((i, pre, kan))
        if len(picked) == k:
            break
    if len(picked) < k:
        print(f"[STAGE2] only {len(picked)} distinct finite designs in the final population "
              f"(asked for {k})", flush=True)

    epochs = smoke_epochs if smoke_epochs is not None else FULL_EPOCHS
    subsample = smoke_subsample if smoke_subsample is not None else FULL_SUBSAMPLE
    print(f"[STAGE2] {run_dir}: {len(picked)} designs, {epochs} ep, subsample {subsample or 'all'}, "
          f"jobs {jobs}{' (SMOKE)' if smoke else ''}", flush=True)
    t0 = time.time()
    n_gpus = 1 if os.environ.get("CUDA_VISIBLE_DEVICES", "") != "" else 0
    outs = Parallel(n_jobs=min(jobs, len(picked)), backend="loky", prefer="processes")(
        delayed(mq.evaluate_vector_worker)(np.asarray(pop[i], dtype=float), weights, False, n_gpus,
                                           epochs, subsample, EVAL_SEED_BASE + r)
        for r, (i, _, _) in enumerate(picked))
    wall = time.time() - t0

    S = mq._safe_serialize
    cands = []
    for r, ((i, pre, kan), (_, res, cost, info)) in enumerate(zip(picked, outs)):
        c1, info1, res1 = pop_info[i]
        cands.append({
            "stage1_rank": r, "pop_index": i, "vector": [int(x) for x in pop[i]],
            "preproc": S(pre), "kan_config": S(kan), "eval_seed": EVAL_SEED_BASE + r,
            "stage1": {"cost": S(c1), "fidelity": S((res1 or {}).get("fidelity")), "info": S(info1)},
            "stage2": {"cost": S(cost), "fidelity": S((res or {}).get("fidelity")),
                       "per_qubit_fidelity": S((res or {}).get("per_qubit_fidelity")),
                       "fit_s": S(((res or {}).get("timing") or {}).get("fit_s")),
                       "info": S(info), "error": None if res is not None else S((info or {}).get("_error"))},
        })
    ok = [c for c in cands if c["stage2"]["cost"] is not None and np.isfinite(c["stage2"]["cost"])]
    win = min(ok, key=lambda c: c["stage2"]["cost"]) if ok else None
    out = {
        "what": "stage-2 full-budget re-evaluation"
                + (" - SMOKE TEST, not a result" if smoke else ""),
        "created": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_sha": de_common.git_sha(), "run_dir": run_dir, "search_finished": finished,
        "search_gen": state.get("gen"), "search_evals": state.get("evals"),
        "k": k, "weights": weights,
        "recipe": {"epochs": epochs, "subsample": subsample, "batch": TK._BATCH_SIZE,
                   "lr": TK._LR, "gpu_loop": TK._GPU_LOOP},
        "stage1_train_recipe": cfg.get("train_recipe"),
        "wall_s": wall, "n_ok": len(ok),
        "winner": None if win is None else {
            "stage1_rank": win["stage1_rank"], "pop_index": win["pop_index"], "vector": win["vector"],
            "stage2_cost": win["stage2"]["cost"], "stage2_fidelity": win["stage2"]["fidelity"],
            "stage1_cost": win["stage1"]["cost"]},
        "candidates": cands,
    }
    path = os.path.join(run_dir, "stage2_smoke.json" if smoke else "stage2.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1, default=str)

    print(f"[STAGE2] {len(ok)}/{len(cands)} ok in {wall:.0f}s -> {path}")
    print(f"{'r1':>3} {'pop':>4} {'cost1':>9} {'fid1':>7} {'cost2':>9} {'fid2':>7}")
    for c in cands:
        f1, f2, c2 = c["stage1"]["fidelity"], c["stage2"]["fidelity"], c["stage2"]["cost"]
        print(f"{c['stage1_rank']:>3} {c['pop_index']:>4} {c['stage1']['cost']:>9.4f} "
              f"{(f1 if f1 is not None else float('nan')):>7.4f} "
              f"{(c2 if c2 is not None else float('nan')):>9.4f} "
              f"{(f2 if f2 is not None else float('nan')):>7.4f}"
              f"{'  <- winner' if win is c else ''}"
              f"{'  ERROR ' + str(c['stage2']['error']) if c['stage2']['error'] else ''}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--devices", default=None, help="'cpu' or comma-separated GPU ids "
                    "(default: CUDA_VISIBLE_DEVICES, which must then be set)")
    ap.add_argument("--allow_unfinished", action="store_true",
                    help="run on a search without best_config.json (its LAST checkpointed population)")
    ap.add_argument("--smoke_epochs", type=int, default=None)
    ap.add_argument("--smoke_subsample", type=int, default=None)
    args = ap.parse_args(argv)
    return run(args.run_dir, k=args.k, jobs=args.jobs, devices=args.devices,
               allow_unfinished=args.allow_unfinished,
               smoke_epochs=args.smoke_epochs, smoke_subsample=args.smoke_subsample)


if __name__ == "__main__":
    main()
