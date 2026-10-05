#!/usr/bin/env python3
"""
tools/eval_test.py - evaluate a trained checkpoint on the full TEST split.

  eval_test.py --ckpt CKPT.pt [--dataset auto|fermilab|lienhard]
               [--device cpu|cuda|cuda:N] [--out RESULT.json] [--preds]
               [--no_record]

Workflow:
  1. Resolves dataset from checkpoint metadata and verifies matched-filter template.
  2. Evaluates the hardware encoding on the full test split via
     tools/hw_eval.hw_predict with the checkpoint's saved threshold table.
  3. Reports balanced fidelity per qubit + geomean (and F4Q excluding Q2 for the
     full Lienhard layout) with Wilson 95% CIs and class counts.
  4. Writes summary JSON (default <ckpt stem>_test.json), optionally saves
     per-shot predictions (--preds), and records test evaluation in eval JSON.

Device: CPU by default (evaluation is a single forward pass).
"""

import os
import re
import sys
import json
import time
import hashlib
import argparse
from datetime import datetime

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

import qk_config  # noqa: E402

CACHES = {"fermilab": (qk_config.FERMILAB_CACHE, qk_config.FERMILAB_CACHE),
          "lienhard": (qk_config.LIENHARD_CACHE, qk_config.LIENHARD_CACHE)}


def _resolve_data(ckpt, dataset):
    data = (ckpt.get("meta") or {}).get("data")
    if data:
        name = qk_config.dataset_of(data["demod_cache"])
        if dataset not in ("auto", name):
            raise SystemExit(f"--dataset {dataset} but the checkpoint was trained on {name} ({data['demod_cache']})")
        return (name, qk_config.resolve_cache(data["demod_cache"]), qk_config.resolve_cache(data["label_cache"]),
                int(data.get("window_end", 500)))
    if dataset == "auto":
        raise SystemExit("checkpoint carries no meta.data (dataset): refusing under --dataset auto "
                         "- pass --dataset fermilab|lienhard explicitly")
    d, l = CACHES[dataset]
    return dataset, d, l, 500


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def run(ckpt_path, dataset="auto", device="cpu", out=None, preds=False, record=True):
    """Test-split evaluation of one checkpoint; returns the summary dict.
    Call in a fresh process (or after train_ckpt in the same one): the search
    module binds layout and caches at import."""
    import torch

    t0 = time.time()
    ckpt_path = os.path.realpath(ckpt_path)
    sha = sha256_file(ckpt_path)
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    layout = [int(q) for q in ckpt["layout"]]
    name, demod, label, wend = _resolve_data(ckpt, dataset)
    lay_env = " ".join(str(q) for q in layout)
    want = {"DE_MQ_LAYOUT": lay_env, "DE_MQ_DEMOD_CACHE": demod, "DE_MQ_LABEL_CACHE": label,
            "DE_MQ_WINDOW_END": str(wend)}
    _d = (ckpt.get("meta") or {}).get("data") or {}
    tpl = _d.get("template", "diag")          # absent = the production diagonal template
    if tpl != "diag":
        raise SystemExit(f"eval_test: checkpoint uses MF template {tpl!r}; only 'diag' is part of this flow")
    if "de_kanele_multiqubit" in sys.modules:          # in-process (train_ckpt --eval_test)
        mq = sys.modules["de_kanele_multiqubit"]
        have = {"DE_MQ_LAYOUT": " ".join(str(q) for q in mq.QUBIT_LAYOUT_ORDER),
                "DE_MQ_DEMOD_CACHE": mq.DEMOD_CACHE, "DE_MQ_LABEL_CACHE": mq.LABEL_CACHE,
                "DE_MQ_WINDOW_END": str(mq.WINDOW_END)}
        if have != want:
            raise SystemExit(f"eval_test: loaded search module is configured {have}, checkpoint needs {want}")
    else:
        for k, v in want.items():
            if os.environ.get(k, v) != v:
                raise SystemExit(f"eval_test: {k}={os.environ[k]!r} conflicts with the checkpoint ({v!r})")
            os.environ[k] = v
        if device == "cpu":
            os.environ["CUDA_VISIBLE_DEVICES"] = ""
        os.environ.setdefault("KANELE_NO_GPU_CLEANUP", "1")
        import de_kanele_multiqubit as mq
    from train_kanele import export_input_thresholds
    from hw_eval import hw_predict, load_model, split_provenance
    from stats_ci import joint_fidelity_report
    from multiqubit import geomean_fidelity

    dev = torch.device(device if device == "cpu" or torch.cuda.is_available() else "cpu")
    print(f"[EVAL_TEST] {ckpt_path} on {name} test (layout {layout}, device {dev})", flush=True)
    # fit split -> MF weights. An explicit GPU index is honoured as given;
    # plain "cuda" keeps the search's worker device pick.
    explicit = dev.type == "cuda" and dev.index is not None
    mq.worker_init(n_gpus=0 if dev.type == "cpu" or explicit else 1)
    if explicit:
        torch.cuda.set_device(dev)
    model, _ = load_model(ckpt, dev)
    th = np.asarray(ckpt["input_thresholds_int"])
    # The saved table is canonical; a re-export on another device can drift
    # slightly due to float rounding.
    th_re = np.asarray(export_input_thresholds(model.input_layer, dev))
    th_drift = {"n_entries_differ": int((th_re != th).sum()), "max_abs": int(np.abs(th_re - th).max()),
                "device": dev.type}

    lay_tag = "".join(f"q{q}" for q in layout)
    X_te = [np.load(os.path.join(mq.DEMOD_CACHE, f"X_test_q{q}.npy"), mmap_mode="r") for q in layout]
    y_te = np.load(os.path.join(mq.LABEL_CACHE, f"y_test_joint_{lay_tag}.npy")).astype(np.int64)
    F_te = mq.extract_features_perq(X_te, ckpt["preproc"])
    pred = hw_predict(model, th, F_te, dev)
    rep = joint_fidelity_report(pred, y_te, layout)
    rep["threshold_reexport_drift"] = th_drift
    if layout == [5, 4, 3, 2, 1]:
        rep["F4Q_excl_Q2"] = geomean_fidelity({int(q): v for q, v in rep["per_qubit"].items()}, exclude=(2,))

    ev_path = os.path.splitext(ckpt_path)[0] + "_eval.json"
    ev = json.load(open(ev_path)) if os.path.exists(ev_path) else None
    recorded = (ev or {}).get("test", {}).get("fidelity_hardware_encoding")
    if recorded is not None:
        rep["recorded_test_fidelity"] = recorded
        rep["reproduces_recorded_bit_exactly"] = bool(recorded == rep["fidelity"])

    res_path = out or os.path.splitext(ckpt_path)[0] + "_test.json"
    os.makedirs(os.path.dirname(os.path.abspath(res_path)), exist_ok=True)
    preds_path = None
    if preds:
        preds_path = os.path.splitext(res_path)[0] + "_preds.npz"
        np.savez_compressed(preds_path, pred_joint=pred.astype(np.int16), y_joint=y_te.astype(np.int16),
                            layout=np.asarray(layout), ckpt_sha256=sha,
                            note="per-shot hardware-encoding predictions, test-file order")

    fid, ci = rep["fidelity"], rep["fidelity_ci95"]
    label_f = "F" if len(layout) == 1 else "F5Q" if layout == [5, 4, 3, 2, 1] else f"F{len(layout)}Q"
    result = f"{label_f} {fid:.4f} [95% CI {ci[0]:.4f}, {ci[1]:.4f}]"
    if len(layout) > 1:
        result += "; per qubit " + ", ".join(f"Q{q} {v:.4f}" for q, v in rep["per_qubit"].items())
    if "F4Q_excl_Q2" in rep:
        result += f"; F4Q {rep['F4Q_excl_Q2']:.4f}"
    if recorded is not None:
        result += f"; recorded {recorded:.6f} → {'bit-exact' if rep['reproduces_recorded_bit_exactly'] else 'DIFFERS'}"

    summary = {"date": datetime.now().astimezone().isoformat(timespec="seconds"),
               "checkpoint": ckpt_path, "ckpt_sha256": sha, "dataset": name, "layout": layout,
               "device": dev.type, "preds_npz": preds_path, "split": split_provenance(mq),
               "t_s": round(time.time() - t0, 1), **rep}
    json.dump(summary, open(res_path, "w"), indent=1, default=str)
    if record and ev is not None and "test" not in ev:
        # additive only: never rewrite existing keys other tooling parses
        ev["test"] = {"fidelity_hardware_encoding": rep["fidelity"], "per_qubit": rep["per_qubit"],
                      "n_shots": rep["n_shots"], "fidelity_ci95": ci, "read_via": "tools/eval_test.py",
                      "result_json": res_path}
        json.dump(ev, open(ev_path, "w"), indent=1, default=str)
    print(f"[EVAL_TEST] {result}\n[EVAL_TEST] result {res_path}"
          + (f"; per-shot {preds_path}" if preds_path else "") + f" ({time.time() - t0:.0f}s)", flush=True)
    return summary


def _device_arg(s):
    if not re.fullmatch(r"cpu|cuda(:\d+)?", s):
        raise argparse.ArgumentTypeError("device must be cpu, cuda or cuda:N")
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--dataset", default="auto", choices=["auto", "fermilab", "lienhard"])
    ap.add_argument("--device", default="cpu", type=_device_arg, help="cpu | cuda | cuda:N")
    ap.add_argument("--out", default=None, help="summary JSON (default <ckpt stem>_test.json)")
    ap.add_argument("--preds", action="store_true", help="also save per-shot predictions (npz)")
    ap.add_argument("--no_record", action="store_true",
                    help="do not add a 'test' section to <ckpt>_eval.json")
    args = ap.parse_args(argv)
    return run(args.ckpt, args.dataset, args.device, args.out, args.preds, not args.no_record)


if __name__ == "__main__":
    main()
