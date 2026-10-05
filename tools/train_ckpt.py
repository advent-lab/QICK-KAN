#!/usr/bin/env python3
"""
tools/train_ckpt.py - train one configuration (a DE gene vector) and save the
checkpoint the RTL emitter reads: {model_state_dict, kan_config, preproc,
seed, input_thresholds_int, layout, n_qubits, meta} + <out>_eval.json with
the hardware-encoding validation fidelity (Wilson CIs, class counts).

The test split is not read unless --eval_test is given (then
tools/eval_test.py runs in the same process after saving).

The dataset comes from the environment the search module reads at import:
DE_MQ_LAYOUT (default "5 4 3 2 1"), DE_MQ_DEMOD_CACHE / DE_MQ_LABEL_CACHE
(default: the Lienhard cache of qk_config; REQUIRED for layout "1", which
is either the Fermilab qubit or Lienhard Q1), DE_MQ_WINDOW_END (default 500).

Device: --device cpu (default) | cuda | cuda:N.

Example (five-seed retrain of a stage-2 winner, one seed):
  DE_MQ_LAYOUT="5 4 3 2 1" python tools/train_ckpt.py --vec "$(cat winner_vector.json)" \\
      --device cuda --epochs 25 --seed 777 --out $QK_RUN_ROOT/ckpt/EXP/winner_s777.pt
"""

import os
import re
import sys
import json
import time
import argparse
import random

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

import qk_config  # noqa: E402


def setup_env(device):
    """Dataset/layout env the search module reads at import (call BEFORE
    importing de_kanele_multiqubit)."""
    if device == "cpu":
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ.setdefault("KANELE_NO_GPU_CLEANUP", "1")
    lay = os.environ.get("DE_MQ_LAYOUT", "5 4 3 2 1")
    if lay.split() == ["1"]:
        # layout "1" is ambiguous: the Fermilab qubit or Lienhard Q1
        if not (os.environ.get("DE_MQ_DEMOD_CACHE") and os.environ.get("DE_MQ_LABEL_CACHE")):
            raise SystemExit("DE_MQ_LAYOUT='1' is ambiguous (Fermilab or Lienhard Q1): export "
                             "DE_MQ_DEMOD_CACHE and DE_MQ_LABEL_CACHE explicitly")
    else:
        os.environ.setdefault("DE_MQ_DEMOD_CACHE", qk_config.LIENHARD_CACHE)
        os.environ.setdefault("DE_MQ_LABEL_CACHE", qk_config.LIENHARD_CACHE)
    os.environ.setdefault("DE_MQ_WINDOW_END", "500")


def train_one(vec, epochs, subsample, seed, device_name, out, extra_meta=None):
    """Train one gene vector at the given budget, save the checkpoint + its
    _eval.json (val only). Returns (eval_dict, ckpt_dict). The search module
    must already be importable under the env from setup_env."""
    import torch
    import de_kanele_multiqubit as mq
    from train_kanele import train_kanele_and_return_fidelity_multi_qubit, export_input_thresholds
    from hw_eval import hw_predict, split_provenance
    from stats_ci import joint_fidelity_report

    vec = np.asarray(vec, dtype=float)
    pre, kan = mq.decode_vector(vec)
    print(f"[CKPT] layout {mq.QUBIT_LAYOUT_ORDER}: preproc {pre} | kan {kan}", flush=True)

    device = torch.device(device_name if device_name == "cpu" or torch.cuda.is_available() else "cpu")
    np.random.seed(seed); torch.manual_seed(seed); random.seed(seed)
    t0 = time.time()
    # an explicit GPU index is honoured as given; plain "cuda" keeps the
    # search's worker device pick
    explicit = device.type == "cuda" and device.index is not None
    mq.worker_init(n_gpus=0 if device.type == "cpu" or explicit else 1)
    if explicit:
        torch.cuda.set_device(device)
    Xf, yf = mq.X_FIT_PERQ, mq.Y_FIT_JOINT
    if subsample and subsample < len(yf):
        idx = np.sort(np.random.default_rng(seed).choice(len(yf), subsample, replace=False))
        Xf, yf = [x[idx] for x in Xf], np.asarray(yf)[idx]
    F_fit = mq.extract_features_perq(Xf, pre)
    F_val = mq.extract_features_perq(mq.X_VAL_PERQ, pre)
    print(f"[CKPT] features fit {F_fit.shape} val {F_val.shape} ({time.time() - t0:.0f}s)", flush=True)
    fid, per_q, stats, model = train_kanele_and_return_fidelity_multi_qubit(
        dict(kan), (F_fit, yf), (F_val, mq.Y_VAL_JOINT), n_qubits=mq.N_QUBITS,
        layout_order=mq.QUBIT_LAYOUT_ORDER, device=device, epochs=epochs, return_model=True)
    t_train = time.time() - t0
    print(f"[CKPT] trained ({t_train:.0f}s): val geomean {fid:.4f}, active edges {stats['active_edges']}",
          flush=True)

    model.eval()
    th = export_input_thresholds(model.input_layer, device)

    pred_val = hw_predict(model, th, F_val, device)
    rep = joint_fidelity_report(pred_val, np.asarray(mq.Y_VAL_JOINT), mq.QUBIT_LAYOUT_ORDER)
    res = {"val": {"fidelity_hardware_encoding": rep["fidelity"], "per_qubit": rep["per_qubit"],
                   "n_shots": rep["n_shots"],
                   "fidelity_ci95": rep["fidelity_ci95"], "per_qubit_ci95": rep["per_qubit_ci95"],
                   "class_counts": rep["class_counts"], "ci_method": rep["ci_method"]}}
    print(f"[CKPT] val: hardware-encoding fidelity {rep['fidelity']:.4f} "
          f"(95% CI {rep['fidelity_ci95'][0]:.4f}..{rep['fidelity_ci95'][1]:.4f}) per qubit {rep['per_qubit']}",
          flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    meta = {"epochs": epochs, "subsample": subsample, "device": device.type,
            "layout": mq.QUBIT_LAYOUT_ORDER, "vec": vec.tolist(), "seed": seed,
            # the dataset it was trained on - the emitter and eval_test reuse it
            "data": {"demod_cache": mq.DEMOD_CACHE, "label_cache": mq.LABEL_CACHE,
                     "window_end": mq.WINDOW_END, "template": mq.TEMPLATE_MODE},
            "split": split_provenance(mq),
            "note": "trained by tools/train_ckpt.py", **(extra_meta or {})}
    ckpt = {"model_state_dict": model.state_dict(), "kan_config": kan, "preproc": pre, "seed": seed,
            "input_thresholds_int": th, "layout": mq.QUBIT_LAYOUT_ORDER, "n_qubits": mq.N_QUBITS,
            "meta": meta}
    torch.save(ckpt, out)
    ev = {"preproc": pre, "kan": kan, "meta": meta,
          "kan_stats": {k: stats[k] for k in ("layers", "layers_bitwidth", "active_edges", "t_fit_s")
                        if k in stats},
          "train_val_geomean_model_path": float(fid), "t_total_s": round(time.time() - t0, 1), **res}
    json.dump(ev, open(os.path.splitext(out)[0] + "_eval.json", "w"), indent=1, default=str)
    print(f"[CKPT] saved {out}", flush=True)
    return ev, ckpt


def _device_arg(s):
    if not re.fullmatch(r"cpu|cuda(:\d+)?", s):
        raise argparse.ArgumentTypeError("device must be cpu, cuda or cuda:N")
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--vec", help="JSON list: a DE gene vector")
    g.add_argument("--calib", help="JSON file with a 'configs' list of gene vectors")
    ap.add_argument("--config", type=int, default=None, help="index into --calib configs")
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--subsample", type=int, default=0, help="fit shots (0 = all)")
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--device", default="cpu", type=_device_arg, help="cpu | cuda | cuda:N")
    ap.add_argument("--out", required=True, help="checkpoint path (.pt)")
    ap.add_argument("--eval_test", action="store_true",
                    help="after saving, evaluate the checkpoint on the TEST split "
                         "(tools/eval_test.py). Default: no test read.")
    args = ap.parse_args(argv)
    setup_env(args.device)

    if args.vec:
        vec = np.array(json.loads(args.vec), dtype=float)
    else:
        vec = np.array(json.load(open(args.calib))["configs"][args.config], dtype=float)
    out = train_one(vec, args.epochs, args.subsample, args.seed, args.device, args.out)
    if args.eval_test:
        import eval_test
        eval_test.run(args.out, device=args.device)
    return out


if __name__ == "__main__":
    main()
