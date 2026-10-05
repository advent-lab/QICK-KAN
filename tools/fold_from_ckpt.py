"""tools/fold_from_ckpt.py - the search fold path run on an emitted tree's
checkpoint: load the trained model on CPU, take the input affine in code
units (train_kanele.input_affine_codes) and fold every group with
kanele_core.fold_groups on the fit-split calibration shots - exactly what
run_experiment prices. Used by tools/price_tree.py to verify search == emitter.

Requires de_kanele_multiqubit.worker_init() to have run (calibration shots,
MF weights) under the manifest's layout.
"""
import os
import sys

import numpy as np
import torch

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
import qk_config  # noqa: E402
import kanele_core as K  # noqa: E402
from train_kanele import (_make_kan_config, _build_input_layer, KANELE_SRC,  # noqa: E402
                          input_affine_codes)
sys.path.insert(0, KANELE_SRC)
from KANQuant import KANQuant  # noqa: E402


def load_model(man):
    """(model on CPU, checkpoint dict) of an emitted tree's manifest."""
    ck = torch.load(man["checkpoint"], map_location="cpu", weights_only=False)
    F = sum(g["f1"] - g["f0"] for g in man["groups"])
    dev = torch.device("cpu")
    cfg = _make_kan_config(ck["kan_config"], F, num_classes=1 << len(man["layout"]))
    model = KANQuant(cfg, _build_input_layer(F, cfg["layers_bitwidth"][0], dev), dev).to(dev)
    model.load_state_dict(ck["model_state_dict"])
    model.eval()
    return model, ck


LIENHARD = (qk_config.LIENHARD_CACHE, qk_config.LIENHARD_CACHE)


def same_data(mq, man):
    """Was this tree emitted on the dataset this process loaded? Manifests
    record it ("data"); a manifest without it is taken as the configured
    Lienhard cache unless its layout is [1], which is ambiguous (Fermilab or
    Lienhard Q1) and therefore never assumed."""
    here = (os.path.realpath(mq.DEMOD_CACHE), os.path.realpath(mq.LABEL_CACHE))
    d = man.get("data")
    if d:
        return tuple(os.path.realpath(qk_config.resolve_cache(d[k])) for k in ("demod_cache", "label_cache")) == here
    if [int(q) for q in man["layout"]] == [1]:
        return False
    return tuple(os.path.realpath(x) for x in LIENHARD) == here


def search_fold(mq, man, model=None):
    """kanele_core.fold_groups on this design, as run_experiment runs it.
    Returns (groups, a_cf)."""
    assert [int(q) for q in man["layout"]] == mq.QUBIT_LAYOUT_ORDER, "layout mismatch"
    assert same_data(mq, man), (f"{man.get('data')} vs this process's caches "
                                f"{mq.DEMOD_CACHE} / {mq.LABEL_CACHE}")
    if model is None:
        model, _ = load_model(man)
    pre = man["preproc"]
    a_cf, b_cf = input_affine_codes(model.input_layer, torch.device("cpu"))
    start, flen = pre["sig_start"], pre["sig_length"]
    groups = K.fold_groups(mq.X_CAL_PERQ, mq.extract_features_perq(mq.X_CAL_PERQ, pre), pre,
                           lambda k, rmf: mq._norm_mf_weights(k, rmf, start, flen),
                           a_cf, b_cf, int(man["kan_layers_bitwidth"][0]))
    return groups, np.asarray(a_cf)
