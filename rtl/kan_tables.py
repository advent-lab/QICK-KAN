"""Vectorized truth-table inference for emitted KANELE KAN cores."""

import numpy as np


def build_table_arrays(kanlut):
    """Per layer: (values[in_f, out_f, n_states] int64, active[in_f, out_f],
    clamp (min,max), in_bits)."""
    out = []
    for i, layer in enumerate(kanlut.KAN.layers):
        in_f, out_f = layer.in_features, layer.out_features
        sspace = layer.output_quantizer.get_bin_state_space(kanlut.is_cuda)
        mn, mx = int(sspace.min()), int(sspace.max())
        n_states = len(kanlut.truth_tables[f"{i}_0_0"]["values_int"])
        vals = np.zeros((in_f, out_f, n_states), dtype=np.int64)
        act = np.zeros((in_f, out_f), dtype=bool)
        for j in range(in_f):
            for k in range(out_f):
                tt = kanlut.truth_tables[f"{i}_{j}_{k}"]
                act[j, k] = tt["acive"] == 1
                if act[j, k]:
                    vals[j, k, :] = np.asarray(tt["values_int"], dtype=np.int64)
        out.append(dict(vals=vals, act=act, clamp=(mn, mx),
                        in_bits=int(layer.in_precision)))
    return out


def kan_int_forward(tables, codes):
    """codes: (N, F) uint in [0, 2^b). Returns final-layer ints (N, n_out)."""
    x = np.asarray(codes, dtype=np.int64)
    for li, T in enumerate(tables):
        if li > 0:
            x = x + (1 << (T["in_bits"] - 1))     # signed -> table index
        in_f, out_f, _ = T["vals"].shape
        acc = np.zeros((x.shape[0], out_f), dtype=np.int64)
        for j in range(in_f):
            acc += T["vals"][j, :, :][:, x[:, j]].T   # (N, out_f)
        mn, mx = T["clamp"]
        x = np.clip(acc, mn, mx)
    return x
