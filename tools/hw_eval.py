"""
tools/hw_eval.py - the hardware-encoding prediction path shared by
tools/train_ckpt.py (val) and tools/eval_test.py (test), so both read a split
through exactly the same code: integer threshold codes -> the model's own
sorted input levels -> the KAN layers -> argmax.
"""

import os

import numpy as np


def hw_predict(model, th, F_arr, device, chunk=None):
    import torch
    # Peak eval memory scales with chunk x features x grid; KANELE_EVAL_CHUNK
    # lowers it on a shared GPU.
    chunk = chunk or int(os.environ.get("KANELE_EVAL_CHUNK", "8192"))
    levels = model.input_layer.get_state_space(device.type == "cuda").flatten().sort().values.to(device)
    codes = np.stack([np.searchsorted(th[f], F_arr[:, f], side="right") for f in range(F_arr.shape[1])], axis=1)
    out = []
    with torch.no_grad():
        ct = torch.tensor(codes, dtype=torch.long, device=device)
        for s in range(0, len(ct), chunk):
            h = levels[ct[s:s + chunk]].float()
            for layer in model.layers:
                h = layer(h)
            out.append(h.argmax(dim=1).cpu())
    return torch.cat(out).numpy()


def load_model(ckpt, device):
    """Rebuild the trained KANQuant from a train_ckpt checkpoint dict (the
    emitters' recipe: _make_kan_config + _build_input_layer + state dict)."""
    import sys
    from train_kanele import _make_kan_config, _build_input_layer, KANELE_SRC
    sys.path.insert(0, KANELE_SRC)
    from KANQuant import KANQuant
    th = np.asarray(ckpt["input_thresholds_int"])
    n_feat = th.shape[0]
    cfg = _make_kan_config(ckpt["kan_config"], n_feat, num_classes=1 << int(ckpt["n_qubits"]))
    model = KANQuant(cfg, _build_input_layer(n_feat, cfg["layers_bitwidth"][0], device), device).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    return model, cfg


def split_provenance(mq):
    """Fit/val sizes and per-qubit class counts of the loaded split (after
    mq.worker_init)."""
    from multiqubit import joint_to_per_qubit

    def counts(y):
        b = joint_to_per_qubit(np.asarray(y), mq.QUBIT_LAYOUT_ORDER)
        return {str(q): [int((b[:, k] == 0).sum()), int((b[:, k] == 1).sum())]
                for k, q in enumerate(mq.QUBIT_LAYOUT_ORDER)}

    return {"val_frac": mq.VAL_FRAC, "val_seed": mq.VAL_SEED,
            "n_fit": int(len(mq.Y_FIT_JOINT)), "n_val": int(len(mq.Y_VAL_JOINT)),
            "fit_class_counts_n0_n1": counts(mq.Y_FIT_JOINT),
            "val_class_counts_n0_n1": counts(mq.Y_VAL_JOINT)}
