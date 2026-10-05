#!/usr/bin/env python3
"""RTL emitter for multi-qubit matched filter and quantized KAN readout."""

import os
import sys
import json
import time
import shutil
import argparse
from datetime import datetime

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)

import qk_config  # noqa: E402

FPGA_PART = "xczu7ev-ffvc1156-2-e"   # part named in KANELE's own build scripts; the OOC bundle sets its own
CLOCK_NS = 5.0
CACHES = {"fermilab": qk_config.FERMILAB_CACHE,
          "lienhard_demod": qk_config.LIENHARD_CACHE,
          "lienhard_label": qk_config.LIENHARD_CACHE}


def parse(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", default=None,
                    help="output tree (default $QK_RUN_ROOT/rtl/<ckpt stem>/<timestamp>_<options>)")
    ap.add_argument("--n_add", type=int, default=None)
    ap.add_argument("--rom_latency", type=int, default=None, choices=[0, 1])
    ap.add_argument("--comb_argmax", action="store_true",
                    help="combinational (0-cycle) argmax, at ANY class count")
    ap.add_argument("--argmax_levels", type=int, default=None,
                    help=">2 classes: comparator levels per pipeline stage (0 = combinational)")
    ap.add_argument("--options_json", default=None,
                    help='the cost model\'s logged choice, e.g. {"n_add":4,"rom_latency":0,"comb_argmax":true}')
    ap.add_argument("--n_sim", type=int, default=200)
    ap.add_argument("--seed", type=int, default=123)
    ap.add_argument("--eval_json", default=None, help="reference fidelity (default: <ckpt>_eval.json)")
    ap.add_argument("--verify_split", default="test", choices=["test", "val"],
                    help="shots the bit-exactness checks and golden vectors use: 'test' (default) or "
                         "'val' (never touches the test split). Selects nothing either way (S' is "
                         "picked on the fit split).")
    ap.add_argument("--trace_len", type=int, default=None,
                    help="default TRACE_LEN of the gated tops: samples per shot as the readout delivers them "
                         "(default: the dataset's recorded trace, Fermilab 770 / Lienhard 1000; 0 = framed by "
                         "shot_start only)")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    ckpt = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    layout = [int(q) for q in ckpt.get("layout", [1])]
    lay_env = " ".join(str(q) for q in layout)
    if os.environ.get("DE_MQ_LAYOUT", lay_env) != lay_env:
        raise SystemExit(f"DE_MQ_LAYOUT={os.environ['DE_MQ_LAYOUT']!r} but the checkpoint's layout is {lay_env!r}")
    os.environ["DE_MQ_LAYOUT"] = lay_env
    data = (ckpt.get("meta") or {}).get("data")
    if data:
        # emit on the checkpoint's own dataset (this machine's copy if the recorded path is absent)
        for key, env in (("demod_cache", "DE_MQ_DEMOD_CACHE"), ("label_cache", "DE_MQ_LABEL_CACHE")):
            target = qk_config.resolve_cache(data[key])
            if os.environ.get(env, target) != target:
                raise SystemExit(f"{env}={os.environ[env]!r} but the checkpoint was trained on {data[key]!r}")
            os.environ[env] = target
        if "window_end" in data:
            # the gene decode (sig_length = window_end - sig_start) and the
            # search's pricing depend on it; adopt it like the caches
            we = str(int(data["window_end"]))
            if os.environ.get("DE_MQ_WINDOW_END", we) != we:
                raise SystemExit(f"DE_MQ_WINDOW_END={os.environ['DE_MQ_WINDOW_END']!r} but the checkpoint "
                                 f"was trained with window_end {we}")
            os.environ["DE_MQ_WINDOW_END"] = we
        tpl = data.get("template", "diag")
        if tpl != "diag":
            raise SystemExit(f"checkpoint uses MF template {tpl!r}; only 'diag' is part of this flow")
    elif layout == [1]:
        # layout [1] is ambiguous: the Fermilab qubit or Lienhard Q1
        if not (os.environ.get("DE_MQ_DEMOD_CACHE") and os.environ.get("DE_MQ_LABEL_CACHE")):
            raise SystemExit("layout [1] checkpoint without recorded data is ambiguous (Fermilab or "
                             "Lienhard Q1): export DE_MQ_DEMOD_CACHE and DE_MQ_LABEL_CACHE")
    else:
        os.environ.setdefault("DE_MQ_DEMOD_CACHE", CACHES["lienhard_demod"])
        os.environ.setdefault("DE_MQ_LABEL_CACHE", CACHES["lienhard_label"])
    os.environ.setdefault("DE_MQ_WINDOW_END", "500")
    os.environ.setdefault("KANELE_NO_GPU_CLEANUP", "1")

    import de_kanele_multiqubit as mq
    import kanele_core as K
    from kanele_core import quantize_weights
    from train_kanele import _make_kan_config, _build_input_layer, KANELE_SRC, input_affine_codes
    from multiqubit import per_qubit_fidelity_from_joint
    import templates as T
    from golden import golden_folded_mf, fold_weights
    from kan_tables import build_table_arrays, kan_int_forward
    sys.path.insert(0, KANELE_SRC)
    from KANQuant import KANQuant
    from KAN_LUT import KAN_LUT

    # ---- options: the cost model's logged choice, CLI overrides ----
    # Defaults = the fixed implementation configuration: n_add 4 + ROM
    # latency 0 + combinational argmax offered. argmax_levels None = the cost
    # model's picker chooses the tree depth (it may prefer a registered one).
    opts = {"n_add": 4, "rom_latency": 0, "comb_argmax": True, "argmax_levels": None}
    if args.options_json:
        opts.update({k: v for k, v in json.loads(args.options_json).items() if k in opts or k == "t2b"})
    for k in ("n_add", "rom_latency", "argmax_levels"):
        if getattr(args, k) is not None:
            opts[k] = getattr(args, k)
    if args.comb_argmax:
        opts["comb_argmax"] = True
    if opts.get("t2b"):
        raise SystemExit("the T2b streaming layer-0 option is not part of this flow")

    pre, kan = ckpt["preproc"], ckpt["kan_config"]
    th_saved = np.asarray(ckpt["input_thresholds_int"], dtype=np.int64)
    nq = len(layout)
    n_classes = 1 << nq
    start, flen = int(pre["sig_start"]), int(pre["sig_length"])
    b_in = int(kan["input_bitwidth"])
    cmax = (1 << b_in) - 1
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    tag = f"nadd{opts['n_add']}_rom{opts['rom_latency']}" + \
        ("_cargmax" if opts["comb_argmax"] else
         (f"_arg{opts['argmax_levels']}" if opts.get("argmax_levels") is not None else "_argauto"))
    out_root = args.out or os.path.join(qk_config.RUN_ROOT, "rtl",
                                        os.path.splitext(os.path.basename(args.ckpt))[0], f"{ts}_{tag}")
    for sub in ("preproc", "top", "sim"):
        os.makedirs(os.path.join(out_root, sub), exist_ok=True)
    print(f"[MQ] {args.ckpt}: layout {layout}, preproc {pre}\n[MQ] kan {kan}\n[MQ] options {opts}\n[MQ] out {out_root}",
          flush=True)

    # ---- feature groups, in the extractor's order ----
    groups, off = [], 0
    for k in range(nq):
        nq_pre = len(pre["num_filter"])
        ft_all = pre.get("filt_type") or [2] * nq_pre       # matched filter unless recorded otherwise
        sn_all = pre.get("post_shift") or [0] * nq_pre      # no post-shift
        ft, nf = int(ft_all[k]), int(pre["num_filter"][k])
        s_m, s_n = int(pre["pre_shift"][k]), int(sn_all[k])
        if ft != 2:
            raise SystemExit(f"qubit {layout[k]}: filt_type {ft} (integrator) is not supported; "
                             "every qubit must be a matched filter")
        kinds = ["mf", "rmf"] if pre["use_rmf"][k] else ["mf"]
        for kind in kinds:
            groups.append(dict(k=k, q=layout[k], kind=kind, nf=nf, s_m=s_m, s_n=s_n,
                               f0=off, f1=off + 2 * nf, module=f"pp_q{layout[k]}_{kind}"))
            off += 2 * nf
    F = off
    assert th_saved.shape == (F, cmax), (th_saved.shape, F, cmax)

    # ---- model on CPU + float64 threshold table ----
    device = torch.device("cpu")
    cfg = _make_kan_config(kan, F, num_classes=n_classes)
    model = KANQuant(cfg, _build_input_layer(F, cfg["layers_bitwidth"][0], device), device).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    # The input pipeline as an affine map into code units: the same helper the
    # search's cost uses (train_kanele.input_affine_codes: the large-step
    # float64 probe + the uniform-level-grid check), and the same float64
    # threshold table (kanele_core.fold_thresholds). Non-decreasing, not
    # strictly: where a feature's integer range is coarser than the code grid
    # (a_f > 1 code per unit), consecutive codes share an integer threshold
    # and the code between them is unreachable, which is exact in hardware (count of
    # T_j <= x), just a skipped code.
    a_cf, b_cf = input_affine_codes(model.input_layer, device)
    th = K.fold_thresholds(a_cf, b_cf, b_in)
    n_skip = int((np.diff(th, axis=1) == 0).sum())
    drift = np.abs(th - th_saved)
    spacing = np.diff(th_saved, axis=1).min(axis=1, keepdims=True)
    pos = spacing[:, 0] > 0
    assert (drift[pos] < spacing[pos]).all(), "float64 reduction drifts >= 1 code step"
    print(f"[MQ] float64 threshold table: max drift vs saved {drift.max()}; {n_skip} unreachable code(s) "
          f"from coincident thresholds on {int((~pos).sum())} feature(s)", flush=True)

    # ---- data: fit split (weights), test (or val) split (verification) ----
    # X_te / y_te hold the VERIFICATION split: test by default, val with
    # --verify_split val.
    t0 = time.time()
    mq.worker_init(n_gpus=0)
    lay_tag = "".join(f"q{q}" for q in layout)
    vsplit = args.verify_split
    if vsplit == "test":
        X_te = [np.load(os.path.join(mq.DEMOD_CACHE, f"X_test_q{q}.npy"), mmap_mode="r") for q in layout]
        y_te = np.load(os.path.join(mq.LABEL_CACHE, f"y_test_joint_{lay_tag}.npy")).astype(np.int64)
    else:
        X_te = list(mq.X_VAL_PERQ)
        y_te = np.asarray(mq.Y_VAL_JOINT).astype(np.int64)
    F_te = mq.extract_features_perq(X_te, pre)
    codes_te = np.stack([np.searchsorted(th[f], F_te[:, f], side="right") for f in range(F)], axis=1)
    codes_saved = np.stack([np.searchsorted(th_saved[f], F_te[:, f], side="right") for f in range(F)], axis=1)
    cmaxd = int(np.abs(codes_te - codes_saved).max())
    assert cmaxd <= 1, "float64 vs saved-table codes differ by > 1"
    print(f"[MQ] {vsplit} features {F_te.shape} ({time.time() - t0:.0f}s); float64 vs saved codes agree "
          f"{float((codes_te == codes_saved).mean()) * 100:.4f}% (max|d| {cmaxd})", flush=True)

    # ---- S' selection: the shared scan on the fit-split calibration shots ----
    t0 = time.time()
    folds = {(fo["k"], fo["kind"]): fo for fo in K.fold_groups(
        mq.X_CAL_PERQ, mq.extract_features_perq(mq.X_CAL_PERQ, pre), pre,
        lambda k_, rmf: mq._norm_mf_weights(k_, rmf, start, flen), a_cf, b_cf, b_in)}
    fold_calibration = dict(split="fit", n=len(mq.X_CAL_PERQ[0]), n_calib_const=K.FOLD_CAL_N,
                            seed=K.FOLD_CAL_SEED, val_frac=mq.VAL_FRAC, val_seed=mq.VAL_SEED)
    print(f"[MQ] fold S' picked on {fold_calibration['n']} fit-split calibration shots "
          f"({time.time() - t0:.1f}s): " + ", ".join(f"q{layout[k_]}{kd}:S'{fo['S2']}/W'{fo['W']}"
                                                  for (k_, kd), fo in folds.items()), flush=True)

    # ---- per-group folded preprocessors ----
    codes_fold = np.empty_like(codes_te)
    preprocs, mems, gman = [], [], []
    for g in groups:
        k, nf, s_m, s_n = g["k"], g["nf"], g["s_m"], g["s_n"]
        spw = flen // nf
        n_used = spw * nf
        sl = slice(g["f0"], g["f1"])
        X_win = np.asarray(X_te[k][:, start:start + n_used, :])
        # S' is SELECTED on the fit-split calibration shots by the shared scan
        # (kanele_core.fold_groups -> golden.fold_scan_s2, the same call the
        # search's cost makes); the verification split only VERIFIES it.
        fo = folds[(k, g["kind"])]
        assert (fo["f0"], fo["f1"]) == (g["f0"], g["f1"]), "fold groups out of extractor order"
        w_I, w_Q = mq._norm_mf_weights(k, g["kind"] == "rmf", start, flen)
        qI = quantize_weights(w_I, T.SAMPLE_IN_W - s_m)[:n_used].astype(np.float64)
        qQ = quantize_weights(w_Q, T.SAMPLE_IN_W - s_m)[:n_used].astype(np.float64)
        a_g, b_g = a_cf[sl], b_cf[sl]
        S2 = fo["S2"]
        wfI, wfQ, P, ideal_I, ideal_Q = fold_weights(qI, qQ, a_g, b_g, S2, nf, s_n)
        assert np.array_equal(wfI, fo["wfI"]) and np.array_equal(wfQ, fo["wfQ"]) \
            and np.array_equal(P, fo["P"]), f"{g['module']}: fold constants differ from the scan's"
        cf = golden_folded_mf(X_win, s_m, wfI, wfQ, P, S2, b_in, nf)      # verification
        maxd = int(np.abs(cf - codes_te[:, sl]).max())
        agree = float((cf == codes_te[:, sl]).mean())
        sig_I = X_win[:, :, 0].astype(np.int64) >> s_m
        sig_Q = X_win[:, :, 1].astype(np.int64) >> s_m
        margins = []
        for w in range(nf):
            s0, e0 = w * spw, (w + 1) * spw
            margins.append(float((np.abs(sig_I[:, s0:e0]) @ np.abs(wfI[s0:e0] - ideal_I[s0:e0])).max()
                                 / (1 << S2)))
            margins.append(float((np.abs(sig_Q[:, s0:e0]) @ np.abs(wfQ[s0:e0] - ideal_Q[s0:e0])).max()
                                 / (1 << S2)))
        fold = dict(S2=S2, wfI=wfI, wfQ=wfQ, P=P, codes=cf, maxd=maxd, agree=agree, margins=margins)
        approx = fo["tier"] == 2
        if approx:
            # Tier 2: the fold applies the affine to the EXACT sum while the
            # extractor floors it; when a feature unit is a sizable fraction
            # of a code (a_f large) that floor flips boundary shots by +-1
            # code at any S'. The scan took the best S' with max|d| <= 1; the
            # end-to-end fidelity check below is the gate.
            print(f"[MQ] {g['module']}: fold APPROXIMATE (tier 2): best S'={S2}, calibration agreement "
                  f"{fo['agree'] * 100:.3f}%, max|d| {fo['maxd']}; a_f {np.round(a_g, 4).tolist()} codes/unit",
                  flush=True)
        if maxd > 1 or (not approx and agree < 0.995):
            print(f"[MQ] WARNING {g['module']}: calibration-picked S'={S2} verifies at {agree * 100:.3f}% "
                  f"(max|d| {maxd}) on {vsplit}: below the tier-1 bar it met on calibration", flush=True)
        w2 = int(max(np.abs(fold["wfI"]).max(), np.abs(fold["wfQ"]).max(), 1)).bit_length() + 1
        assert w2 == fo["W"], f"{g['module']}: emitted W' {w2} != the scan's {fo['W']}"
        acc2 = T.folded_acc_width(spw, T.SAMPLE_IN_W - s_m, max(np.abs(fold["wfI"]).max(),
                                                                np.abs(fold["wfQ"]).max()), np.abs(fold["P"]).max())
        mem = f"{g['module']}_weights.mem"
        T.write_weight_mem(os.path.join(out_root, "preproc", mem), fold["wfI"], fold["wfQ"], w2,
                           header=(f"FOLDED weights ({g['kind']}, qubit {g['q']}): w'=round(a_f w_hat 2^(S'-s_n))",
                                   f"S'={fold['S2']} s_n={s_n} weight_bitwidth={w2} layout: interleaved I/Q"))
        # priced == built: the MF area features the search priced (fold_groups
        # on the same calibration shots) == the ROM + accumulator written here
        words = [ln.strip() for ln in open(os.path.join(out_root, "preproc", mem))
                 if ln.strip() and not ln.startswith("//")]
        v = np.array([int(x, 2) for x in words], dtype=np.int64)
        v = np.where(v >= 1 << (w2 - 1), v - (1 << w2), v)
        built = K.mf_rom_features(v[0::2], v[1::2], w2)
        assert (built["MROMC"], built["MTRANS"], acc2) == (fo["MROMC"], fo["MTRANS"], fo["acc_w"]), \
            f"{g['module']}: priced MF features {(fo['MROMC'], fo['MTRANS'], fo['acc_w'])} != built " \
            f"{(built['MROMC'], built['MTRANS'], acc2)}"
        sv = T.emit_preproc_sv(g["module"], flen, nf, s_m, "mf", "folded", WW=w2, ACCW=acc2,
                               mem_file=mem, b=b_in, preload_i=fold["P"][:nf], preload_q=fold["P"][nf:],
                               S2=fold["S2"], n_stream=flen)
        codes_fold[:, sl] = fold["codes"]
        mems.append(mem)
        info = dict(S2=fold["S2"], weight_w=w2, acc_w=acc2, preloads=fold["P"].tolist(),
                    code_agreement=fold["agree"], code_maxdiff=fold["maxd"],
                    calib_agreement=fo["agree"], calib_maxdiff=fo["maxd"],
                    margin_bound_bins_max=max(fold["margins"]), fold_tier=2 if approx else 1,
                    a_f_codes_per_unit=[float(x) for x in a_g])
        print(f"[MQ] {g['module']}: T2 fold S'={fold['S2']} W'={w2} ACC={acc2} (picked on {len(mq.X_CAL_PERQ[0])} "
              f"fit-split calibration shots, agree {fo['agree'] * 100:.3f}%); {vsplit} verification "
              f"{fold['agree'] * 100:.3f}% (max|d| {fold['maxd']})", flush=True)
        open(os.path.join(out_root, "preproc", f"{g['module']}.sv"), "w").write(sv)
        preprocs.append({"module": g["module"], "stream": g["q"], "n_codes": 2 * nf})
        gman.append({**{k_: g[k_] for k_ in ("q", "kind", "nf", "s_m", "s_n", "module", "f0", "f1")},
                     "n_used": n_used, "tail": flen - n_used, **info})

    # ---- KANELE core ----
    kan_dir = os.path.join(out_root, "kan")
    if os.path.exists(kan_dir):
        shutil.rmtree(kan_dir)
    os.makedirs(kan_dir)
    kanlut = KAN_LUT(kan_dir, {"model_state_dict": ckpt["model_state_dict"]}, cfg, model.input_layer, "cpu")
    kanlut.generate_firmware(adder_tree=True, clock_period=CLOCK_NS, n_add=opts["n_add"], fpga_part=FPGA_PART)
    fw_dir = os.path.join(kan_dir, "firmware")
    n_rom = T.set_kan_rom_latency(fw_dir, opts["rom_latency"])
    # KAN output registered AFTER saturation: same latency, same values; the
    # GHDL gate re-checks both on exactly these files.
    n_osat = T.set_kan_output_sat_register(fw_dir)
    n_mem = 0
    for i, layer in enumerate(kanlut.KAN.layers):
        bits = layer.out_precision
        for j in range(layer.in_features):
            for kk in range(layer.out_features):
                tt = kanlut.truth_tables[f"{i}_{j}_{kk}"]
                p = os.path.join(fw_dir, "mem", f"lut_{i}_{j}_{kk}.mem")
                if tt["acive"] == 0:
                    assert not os.path.exists(p)
                    continue
                raw = [int(x, 16) for x in open(p).read().split()]
                dec = [(v - (1 << bits)) if v >= (1 << (bits - 1)) else v for v in raw]
                assert dec == list(np.clip(tt["values_int"], -(1 << (bits - 1)), (1 << (bits - 1)) - 1)), p
                n_mem += 1
    assert n_rom == n_mem, (n_rom, n_mem)
    tables = build_table_arrays(kanlut)
    spot = codes_te[np.random.default_rng(0).choice(len(codes_te), 200, replace=False)]
    ref = np.stack([kanlut._inference_sample(torch.tensor(s)).numpy() for s in spot])
    assert np.array_equal(kan_int_forward(tables, spot), ref), "table inference != KAN_LUT"
    print(f"[MQ] KAN: {n_mem} edge ROMs verified against the truth tables", flush=True)
    # priced == built: the search's truth tables (model_truth_tables_fast,
    # what it prices KAN area from) == the tables just built into the ROMs
    from train_kanele import model_truth_tables_fast
    tt_search = model_truth_tables_fast(model)
    assert set(tt_search) == set(kanlut.truth_tables) and all(
        tt_search[e]["acive"] == kanlut.truth_tables[e]["acive"]
        and list(tt_search[e]["values_int"]) == list(kanlut.truth_tables[e]["values_int"])
        for e in kanlut.truth_tables), "search truth tables != emitted KAN_LUT tables"
    kan_area_features = K.kan_final_features(cfg["layers"], cfg["layers_bitwidth"], kanlut.truth_tables,
                                             cfg["grid_size"], cfg["spline_order"])
    print(f"[MQ] KAN: search truth tables == emitted tables ({len(tt_search)} edges); ROMC "
          f"{kan_area_features['ROMC']:.0f} TRANS {kan_area_features['TRANS']:.0f}", flush=True)

    # ---- end to end: table-code path == model; folded path fidelity ----
    outs_tab = kan_int_forward(tables, codes_te)
    preds_tab = outs_tab.argmax(axis=1)
    lv = model.input_layer.get_state_space(False).flatten().sort().values
    pm = []
    with torch.no_grad():
        ct = torch.tensor(codes_te, dtype=torch.long)
        for s0 in range(0, len(ct), 8192):
            h = lv[ct[s0:s0 + 8192]].float()
            for layer in model.layers:
                h = layer(h)
            pm.append(h.argmax(dim=1))
    preds_model = torch.cat(pm).numpy()
    n_diff = int((preds_tab != preds_model).sum())
    assert n_diff == 0, f"LUT-integer path differs from the model on {n_diff} shots"
    outs_fold = kan_int_forward(tables, codes_fold)
    preds_fold = outs_fold.argmax(axis=1)
    fid_tab, pq_tab = per_qubit_fidelity_from_joint(preds_tab, y_te, layout)
    fid_fold, pq_fold = per_qubit_fidelity_from_joint(preds_fold, y_te, layout)
    ev_path = args.eval_json or os.path.splitext(args.ckpt)[0] + "_eval.json"
    fid_ref = None
    if os.path.exists(ev_path):
        # the reference on the SAME split (a "test" section exists only after
        # a tools/eval_test.py read)
        fid_ref = json.load(open(ev_path)).get(vsplit, {}).get("fidelity_hardware_encoding")
        if fid_ref is not None:
            assert abs(fid_tab - fid_ref) < 5e-4, f"table-path fidelity {fid_tab} vs reference {fid_ref}"
    assert abs(fid_fold - fid_tab) < 5e-4, f"folded path {fid_fold} vs table path {fid_tab}"
    print(f"[MQ] {vsplit.upper()} ({len(y_te)} shots): table path {fid_tab:.5f} (== model, 0 diffs; reference "
          f"{fid_ref}), folded path {fid_fold:.5f}; per qubit {dict((q, round(v, 4)) for q, v in pq_fold.items())}",
          flush=True)

    # ---- latency, argmax, tops ----
    max_fan = [int(Tb["act"].sum(axis=0).max()) for Tb in tables]
    kan_lat = T.kan_latency(max_fan, opts["n_add"], opts["rom_latency"])
    # exact cycles: the fan-in the search logs and prices (train_kanele._edge_stats:
    # the model's pruning mask) == the fan-in of the tables built here
    sel_fan = [int(layer.spline_selector.sum(dim=1).max().item()) for layer in model.layers]
    assert sel_fan == max_fan, f"search-side max fan-in {sel_fan} != emitted {max_fan}"
    assert K.kan_cycles(sel_fan, opts["n_add"], opts["rom_latency"], False) == kan_lat, \
        "kanele_core.kan_cycles != templates.kan_latency"
    # Argmax depth: ask the COST MODEL rather than hard-coding one, so the
    # emitted design is exactly the one that was priced. An explicit
    # --argmax_levels still wins.
    ci = None
    if n_classes == 2:
        arg_levels = 0 if opts["comb_argmax"] else 1
    elif opts.get("argmax_levels") is not None:
        arg_levels = int(opts["argmax_levels"])
        print(f"[MQ] argmax: {arg_levels} levels/stage (explicitly requested)", flush=True)
    else:
        res_cost = {"fidelity": 0.9,
                    "kan_stats": {"layers": cfg["layers"],
                                  "layers_bitwidth": cfg["layers_bitwidth"],
                                  "active_edges": [int(Tb["act"].sum()) for Tb in tables],
                                  "max_fan_in": max_fan, "area_features": kan_area_features},
                    "preproc": {"sig_length": flen, "filt_type": pre.get("filt_type", [2] * nq),
                                "pre_shift": pre["pre_shift"], "post_shift": pre.get("post_shift", [0] * nq),
                                "num_filter": pre["num_filter"], "use_rmf": pre["use_rmf"]},
                    # the EXACT fold just built (as the search prices it)
                    "fold": K.fold_result(list(folds.values()), nq)}
        _, ci = K._cost_one(res_cost, (0.8, 0.1, 0.1), K.measured_predictors(),
                            {"n_add": opts["n_add"], "rom_latency": opts["rom_latency"],
                             "t2b": False, "comb_argmax": bool(opts["comb_argmax"])},
                            realization="folded", n_qubits=nq, window_end=flen, t_s_ns=2.0,
                            latency_target_ns=K.latency_target_ns(nq), area_luts_only=False)
        arg_levels = int(ci["argmax"]["levels_per_stage"])
        print(f"[MQ] argmax: cost model picks {arg_levels} levels/stage "
              f"({ci['argmax']['cycles']} cycle(s), {ci['argmax']['clk_ns']:.3f} ns) for a design "
              f"clock of {ci['clk_ns']:.3f} ns (modules at a 5 ns constraint read "
              f"{ci['clk_ns_modules_5ns']:.3f})", flush=True)
        opts["argmax_levels"] = arg_levels
    arg_lat = T.argmax_latency(n_classes, arg_levels)
    decision = 1 + kan_lat + arg_lat
    if ci is not None:
        # exact cycles: the cycles the objective priced == built
        assert ci["cycles_total"] == decision, f"priced {ci['cycles_total']} cycles != emitted {decision}"
        print(f"[MQ] exact cycles: priced {ci['cycles_total']} == emitted {decision}; predicted to meet "
              f"307.2 MHz: {ci.get('meets_timing_qick')} (period {ci['clk_ns']:.3f} ns, "
              f"{ci.get('timing_predictor')})", flush=True)
    n_out, out_bw = cfg["layers"][-1], cfg["layers_bitwidth"][-1]
    assert n_out == n_classes
    am = f"argmax_c{n_classes}_w{out_bw}_l{arg_levels}"
    open(os.path.join(out_root, "top", f"{am}.sv"), "w").write(T.emit_argmax_sv(n_classes, out_bw, arg_levels, module=am))
    open(os.path.join(out_root, "top", "top_readout_mq.sv"), "w").write(
        T.emit_top_readout_mq_sv(preprocs, b_in, n_classes, out_bw, kan_lat, am, arg_lat))
    # The readout delivers whole traces, so the trained window [start, start + flen)
    # is cut by a window gate in the two integration tops: the super-packet top
    # (one 32*NQ-bit word per sample, the synthesized top of the OOC bundle) and
    # the per-qubit-stream top. Both verified by the L2 ladder.
    trace_len = args.trace_len if args.trace_len is not None else T.TRACE_LEN_BY_DATASET[
        qk_config.dataset_of(mq.DEMOD_CACHE)]
    window_gate = dict(start=start, length=flen, trace_len=int(trace_len), registered=True)
    open(os.path.join(out_root, "top", "top_readout_mq_axi.sv"), "w").write(
        T.emit_axi_super_wrapper_sv(layout, n_classes, out_bw, window=window_gate))
    open(os.path.join(out_root, "top", "top_readout_mq_gated.sv"), "w").write(
        T.emit_streams_gated_wrapper_sv(layout, n_classes, out_bw, window_gate))
    print(f"[MQ] window gate: samples [{start}, {start + flen}) of each shot, TRACE_LEN {trace_len}", flush=True)
    open(os.path.join(out_root, "top", "kan_flat.vhd"), "w").write(T.emit_kan_flat_vhd())
    print(f"[MQ] decision latency {decision} cycles = 1 + KAN {kan_lat} (fan-ins {max_fan}) + argmax {arg_lat}",
          flush=True)

    # ---- golden vectors (real shots of the verification split) ----
    rng = np.random.default_rng(args.seed)
    sel = np.sort(rng.choice(len(y_te), args.n_sim, replace=False))
    raw = np.stack([np.asarray(X_te[k][sel, start:start + flen, :]) for k in range(nq)], axis=1).astype(np.int32)
    np.savez_compressed(os.path.join(out_root, "sim", "golden_vectors.npz"), sel=sel, raw=raw,
                        codes_folded=codes_fold[sel], kan_out_int_folded=outs_fold[sel],
                        pred_state_folded=preds_fold[sel], y=y_te[sel], layout=np.asarray(layout))
    sim_dir = os.path.join(fw_dir, "sim")
    os.makedirs(sim_dir, exist_ok=True)
    with open(os.path.join(sim_dir, "vectors_in.txt"), "w") as f:
        f.writelines(" ".join(str(int(v)) for v in r) + "\n" for r in codes_fold[sel])
    with open(os.path.join(sim_dir, "vectors_out.txt"), "w") as f:
        f.writelines(" ".join(str(int(v)) for v in r) + "\n" for r in outs_fold[sel])
    kanlut._write_tb(latency=kan_lat + 4)
    kanlut._write_sim_tcl()

    man = {"generated": datetime.now().isoformat(timespec="seconds"), "emitter": "rtl/emit_mq_design.py",
           "checkpoint": os.path.realpath(args.ckpt), "layout": layout, "preproc": pre, "kan_config": kan,
           "kan_layers": cfg["layers"], "kan_layers_bitwidth": cfg["layers_bitwidth"],
           "groups": gman, "fold_calibration": fold_calibration,
           "data": {"demod_cache": mq.DEMOD_CACHE, "label_cache": mq.LABEL_CACHE}, "window_samples": flen,
           "window_gate": window_gate,
           "kan_latency_cycles": kan_lat, "kan_output_register": "after saturation",
           "mf_use_dsp": True,
           "kan_options": {"n_add": opts["n_add"], "rom_latency": opts["rom_latency"],
                           "comb_argmax": bool(opts["comb_argmax"]), "argmax_levels": arg_levels,
                           "max_fan_in_per_layer": max_fan},
           "argmax": {"module": am, "classes": n_classes, "levels_per_stage": arg_levels, "latency": arg_lat},
           "decision_latency_cycles": {"mq_folded": decision},
           f"{vsplit}_fidelity": {"table_path": fid_tab, "folded_path": fid_fold, "reference": fid_ref,
                                  "per_qubit_folded": {str(q): v for q, v in pq_fold.items()}},
           "verify_split": vsplit, f"n_{vsplit}_shots": int(len(y_te)), "n_sim_vectors": int(args.n_sim),
           "fpga_part": FPGA_PART, "clock_ns": CLOCK_NS}
    json.dump(man, open(os.path.join(out_root, "manifest.json"), "w"), indent=1, default=str)
    print(f"[MQ] DONE. manifest: {os.path.join(out_root, 'manifest.json')}", flush=True)
    return out_root


if __name__ == "__main__":
    main()
