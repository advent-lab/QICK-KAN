"""Hardware cost models, search objectives, and fold calculations."""

import os
import json
import math
import inspect

import numpy as np

# Defaults for predict_resources_kan when called directly from this module.
# The DE search goes through the wrapper in de_helpers, whose own
# KAN_N_ADD / KAN_LUT_MODEL globals (set by the launch CLI) win.
KAN_N_ADD = max(2, int(os.environ.get("DE_KAN_N_ADD", "2")))
KAN_LUT_MODEL = os.environ.get("DE_KAN_LUT_MODEL", "linear_no_intercept")

# -----------------------
# Feature extractors: the MF / RMF weights and the integer extractors live in
# kanele_preproc/, one function per file; re-exported here.
# -----------------------
from kanele_preproc import (  # noqa: E402,F401
    quantize_weights, compute_weights, compute_rmf_weights,
    extract_features_mf, extract_features_int,
)

# ----------------------
# Resource predictors (Preprocessor)
# ----------------------
def predict_resources_dp(N, WINDOWS, WEIGHT_W, PRE_SHIFT, POST_SHIFT):
    """
    Predict FPGA resources for the plain matched-filter dot-product block
    (logged per qubit by the search; priced only by the legacy "separate"
    realization).

    Degree-3 polynomial ridge fit over Vivado synthesis results.
      DSP-path LUTs R^2=0.9999  WNS R^2=0.9749
      LUT-path LUTs R^2=0.6747  WNS R^2=0.7075

    Call convention: PRE_SHIFT is the pre-shift s_m, POST_SHIFT the
    post-shift s_n. Per-block clock is 3.0 - WNS against the 3 ns target.
    """
    from itertools import combinations_with_replacement

    _COEFFS_DSP_LUTS = [
        -0.04478683523800831, -6.17592646788339, 1146.8053118293026, 88.16392517431096,
        17.551023419941707, 318.85698454844356, 0.03581380348717392, -14.213612686629785,
        2.4230120358073384, -8.12973400824686, -2.8670835649822815, 72.1335384381125,
        48.07925232170851, 1319.1004370840087, 45.64540587195561, -72.78251850232931,
        93.74053536925675, -46.30823534330628, 88.00635148293813, 367.0240168011796,
        8.814893303062082, -4.638618595365074e-05, 0.017382053944743348, -0.0070250437236580865,
        0.02901475787035679, 0.0009600618126341942, -0.45781535706043375, 0.0701705315532486,
        0.24692614488850317, -0.013711156143372705, 0.16808822987870542, -0.030373912959410276,
        0.11779046406733329, -3.5936382731595806, 0.21444199693456412, 0.06559809279441708,
        15.061538389054066, 0.4910757108910011, -15.371589866981285, 2.9423567366598276,
        -4.762017932368266, 9.148239451449513, -0.5437859213897949, -285.3309480578026,
        -8.629549905343689, -5.963997156329655, -0.4778790782614477, 10.243327858282164,
        0.5907021116422739, -60.28112732080205, -1.531176903273614, -1.5356541795617786,
        334.7230501107838, -78.02029318471601, -4.076965610934806, -0.3773177248288413
    ]
    _COEFFS_DSP_WNS = [
        0.0006167044301267035, 0.09225374985877816, -4.977177096189954, -3.6914001086117474,
        -0.08455330659230283, -0.07932647930373997, -0.000900058814456707, 0.06431521045510896,
        0.028642110966956104, 0.1115598022123275, 0.0014103171921327484, -0.8440545990155871,
        -0.26167246720542575, -5.724723953380052, 0.3977505245603454, 0.2833920157632381,
        -4.215938035929855, 0.06180024404503217, -0.4264965386359041, -0.117083040415515,
        -0.21223450768220026, 1.1981888377726735e-06, -6.815111286773146e-05, -2.5856862414963544e-05,
        -0.00014141351619084697, -1.1277619714089582e-05, 0.0005135248678583837, -0.00021983855234675165,
        -0.0010366751081143447, -3.238820957202071e-05, -7.476134015471647e-05, -0.0015726781473122597,
        7.667574109420858e-06, 0.004278132610906815, 0.0014377350084504303, 0.0006791891938112693,
        0.015614326521725359, 0.03512117168764425, 0.0781431356903338, -0.01331556781159425,
        0.00888961363586633, -0.010509879565182251, -0.0009382619535634653, 1.239447814916799,
        -0.0480377463223607, -0.026161758202874107, -0.0074715803925612875, -0.021441788247123103,
        -0.0029770465093322835, 1.068711653334985, -0.007070246680074848, 0.0024187393711350928,
        -1.6251520126351207, -0.1094625717970615, 0.034061238386980004, -0.013034662222439538
    ]
    _COEFFS_LUT_LUTS = [
        0.07408403237158379, 11.020675131639548, 304.1461028500536, -455.1558017706191,
        29.370617271093067, -582.3855699016124, -0.040344366928720836, -0.9384575182234831,
        0.776697125177433, 0.2860790760220242, 2.5231701819108996, -52.68155341879811,
        1.0134015656098296, -11.931177438299732, 36.64145865103699, 40.1256863984822,
        -0.026542515260504114, 6.299033426346715, 0.38389640439303363, -9.906304894891703,
        -9.241670405114862, 3.964463764560833e-05, 0.0009362717766947526, -0.0003988631721085767,
        -0.0006550436936549886, -0.002411739373542332, 0.028587981550839192, -0.0027380335782107856,
        0.04393269919486631, -0.061169144311727486, -0.02057843143959559, -6.344871614771819e-05,
        -0.012328235190630643, 0.011009111783278236, -0.00025352842928327846, -0.00950070341978737,
        5.471880330801714, -0.6044958684731824, -0.15651735861485094, -2.443830256453449,
        0.46984894719172127, 0.03581341495264896, 0.07362460503750684, -0.8205107104359702,
        0.08712216851956525, 0.7432452961056883, -1.459111973408476, -0.39096748969197614,
        -0.3461758033687396, 0.5851874783098219, 0.6599647400629138, 0.20814114008344584,
        -1.0456280778434748, -0.10427616833337303, 0.9070750752252534, 0.3380340013986758
    ]
    _COEFFS_LUT_WNS = [
        -0.0001953238154983864, -0.029056167007378186, -0.5435629629775051, 1.931096628715311,
        -0.40531766400673425, 0.38230382870148705, 0.00012028351054460269, 0.004085184976067683,
        -0.005486210588018427, -0.0022092779368935887, -0.0011637962863870507, -0.060361877713492114,
        -0.02891661133360076, -0.053952126417522055, 0.014177257844276198, -0.06653099977104689,
        -0.05921781089220944, -0.008823536384763834, 0.26327253187570804, -0.02686304866059712,
        -0.003648056077493256, -1.0638647427070602e-07, -5.253626537804479e-06, 4.071780056902341e-06,
        4.469751820335155e-07, -1.5763071331553746e-07, 7.840172335672052e-05, 2.078722172153477e-05,
        4.88660822228551e-05, -3.2982874100279114e-05, 4.777877159824889e-05, 0.00015255721344606746,
        4.008089339181068e-05, 9.166798229629652e-06, 0.0001229315657745554, 5.884823563602655e-05,
        0.004366442094312811, -0.0006333831131984485, -4.787433870013548e-05, -0.001103164794588682,
        0.0003082581739597183, 0.001625388634321818, 0.0023615467285601466, 0.0008190451939054355,
        0.0018811876524278779, -0.003955049969455247, 0.002492134414705997, -0.0014769444707042885,
        -0.00031714988785507757, 0.0006474174492190259, -0.001311350900808081, -0.0005975659985458819,
        -0.017151558324267298, -0.00039404271679742826, -0.003093642065011029, 0.0008888423135550399
    ]

    x = [float(N), float(WINDOWS), float(WEIGHT_W),
         float(PRE_SHIFT), float(POST_SHIFT)]
    phi = [1.0]
    for d in range(1, 4):
        for combo in combinations_with_replacement(range(len(x)), d):
            v = 1.0
            for idx in combo:
                v *= x[idx]
            phi.append(v)

    uses_dsp = (WEIGHT_W >= 8 and PRE_SHIFT <= 3) or (WEIGHT_W >= 14 and PRE_SHIFT <= 7)
    if uses_dsp:
        luts = max(0.0, float(sum(a * b for a, b in zip(_COEFFS_DSP_LUTS, phi))))
        wns = float(sum(a * b for a, b in zip(_COEFFS_DSP_WNS, phi)))
        dsps = 2.0
    else:
        luts = max(0.0, float(sum(a * b for a, b in zip(_COEFFS_LUT_LUTS, phi))))
        wns = float(sum(a * b for a, b in zip(_COEFFS_LUT_WNS, phi)))
        dsps = 0.0

    latency_cycles = 1
    # floor guards the polynomial going negative outside the fitted region
    # (WEIGHT_W <= 3, i.e. shift >= 11, outside the searched range [2, 9])
    clk_ns = max(0.01, 3.0 - wns)
    latency_ns = latency_cycles * clk_ns
    return {"LUTs": luts, "DSPs": dsps, "latency_cycles": latency_cycles,
            "latency_ns": latency_ns, "clk_ns": clk_ns, "wns": wns,
            "type": "dp", "path": "dsp" if uses_dsp else "lut"}

def predict_resources_integrator(N, WINDOWS, PRE, POST):
    """Integrator block polynomial (legacy objective only)."""
    luts = 156.4723
    luts += -0.00000136 * (N)
    luts += -178.79726423 * (WINDOWS)
    luts += 3.22738765 * (PRE)
    luts += 0.06454318 * (POST)
    luts += -0.00060839 * (N**2)
    luts += 0.72612320 * (N * WINDOWS)
    luts += -0.03190935 * (N * PRE)
    luts += -0.00052845 * (N * POST)
    luts += 5.69007153 * (WINDOWS**2)
    luts += 0.43204105 * (WINDOWS * PRE)
    luts += 0.01275781 * (WINDOWS * POST)
    luts += -0.09442337 * (PRE**2)
    luts += 0.02671328 * (PRE * POST)
    luts += 0.01715743 * (POST**2)
    luts += 0.00000092 * (N**3)
    luts += -0.00079712 * (N**2 * WINDOWS)
    luts += 0.00003522 * (N**2 * PRE)
    luts += 0.00000022 * (N**2 * POST)
    luts += -0.00078396 * (N * WINDOWS**2)
    luts += -0.00125522 * (N * WINDOWS * PRE)
    luts += -0.00007610 * (N * WINDOWS * POST)
    luts += 0.00023079 * (N * PRE**2)
    luts += -0.00002781 * (N * PRE * POST)
    luts += 0.00010379 * (N * POST**2)
    luts += -0.63050217 * (WINDOWS**3)
    luts += 0.05334427 * (WINDOWS**2 * PRE)
    luts += 0.00947550 * (WINDOWS**2 * POST)
    luts += -0.00850340 * (WINDOWS * PRE**2)
    luts += -0.00799997 * (WINDOWS * PRE * POST)
    luts += 0.00175550 * (WINDOWS * POST**2)
    luts += 0.00038288 * (PRE**3)
    luts += -0.00268832 * (PRE**2 * POST)
    luts += 0.00463555 * (PRE * POST**2)
    luts += -0.00989492 * (POST**3)
    luts = max(luts, 0.0)

    wns = 3.4056
    wns += -0.00000013 * (N)
    wns += -7.80891090 * (WINDOWS)
    wns += 0.00031181 * (PRE)
    wns += 0.00314587 * (POST)
    wns += -0.00005724 * (N**2)
    wns += 0.04352997 * (N * WINDOWS)
    wns += 0.00001089 * (N * PRE)
    wns += -0.00000900 * (N * POST)
    wns += -0.91452990 * (WINDOWS**2)
    wns += -0.00066134 * (WINDOWS * PRE)
    wns += 0.00003986 * (WINDOWS * POST)
    wns += -0.00010850 * (PRE**2)
    wns += -0.00000752 * (PRE * POST)
    wns += 0.00000482 * (POST**2)
    wns += 0.00000008 * (N**3)
    wns += -0.00004866 * (N**2 * WINDOWS)
    wns += -0.00000002 * (N**2 * PRE)
    wns += 0.00000001 * (N**2 * POST)
    wns += 0.00004743 * (N * WINDOWS**2)
    wns += 0.00000183 * (N * WINDOWS * PRE)
    wns += -0.00000011 * (N * WINDOWS * POST)
    wns += 0.00000053 * (N * PRE**2)
    wns += -0.00000004 * (N * PRE * POST)
    wns += 0.00000016 * (N * POST**2)
    wns += 0.12713959 * (WINDOWS**3)
    wns += -0.00005146 * (WINDOWS**2 * PRE)
    wns += 0.00000893 * (WINDOWS**2 * POST)
    wns += 0.00001632 * (WINDOWS * PRE**2)
    wns += -0.00000152 * (WINDOWS * PRE * POST)
    wns += 0.00000695 * (WINDOWS * POST**2)
    wns += -0.00000678 * (PRE**3)
    wns += 0.00000510 * (PRE**2 * POST)
    wns += 0.00001645 * (PRE * POST**2)
    wns += -0.00001230 * (POST**3)
          
    latency_cycles = 1
    clk_ns = max(0.1, 1.0 - wns)
    latency_ns = latency_cycles * clk_ns

    return {"LUTs": luts, "DSPs": 0.0, "latency_cycles": latency_cycles, "latency_ns": latency_ns, "type": "integrator" , "clk_ns" : clk_ns }


# ----------------------
# Legacy KAN resource predictor — fitted on an early Vivado sweep (used only
# by the legacy objective, current_predictors)
# ----------------------
#
# LUT models: post-implementation LUTs regressed against (n0, n1), the ROM
# counts per input-width category. ROMs are categorized by the LUTCost
# equation — layers sharing the same input-width parameter fall in the same
# n-bucket:
#   n0 = active ROMs reading input_bitwidth-wide codes (first KAN layer)
#   n1 = active ROMs reading hidden_bitwidth-wide codes (later layers)
#
# Timing model (fitted; n_add and h1 known before synthesis):
#   Period_ns      = 0.7398*log2(n_add) + 0.00868*h1 + 2.4309
#   Latency_cycles = ceil(log_n_add(in_features)) + ceil(log_n_add(h1)) + 3
#                  (= est_pipeline_depth + 3)
def lut_cost(X, Y):
    """
    LUTCost(X, Y) = Y/3 * (2^(X-4) - (-1)^X)          (Eq. 1)

    Physical LUT cost of one ROM with X-bit input and Y-bit output. This is
    the categorization rule behind the n0/n1 split of the fitted LUT models
    (ROMs with the same input width X share a cost class); it can also be
    used to re-scale per-ROM coefficients when refitting at other bitwidths.
    """
    return (float(Y) / 3.0) * (2.0 ** (int(X) - 4) - (-1.0) ** int(X))


# Fitted LUT regressions: prim_lut = f(n0, n1). In-sample R^2 in comments.
_KAN_LUT_MODELS = {
    "linear_no_intercept":                                      # R^2 = 0.990
        lambda n0, n1: 21.74 * n0 + 17.59 * n1,
    "linear":                                                   # R^2 = 0.994
        lambda n0, n1: 21.37 * n0 + 15.80 * n1 + 2598.8,
    "quadratic":                                                # R^2 = 0.996
        lambda n0, n1: 17.62 * n0 + 28.15 * n1
                       + 0.0009 * n0 ** 2 - 0.0049 * n1 ** 2 - 501.9,
    "interaction":                                              # R^2 = 0.994
        lambda n0, n1: 22.85 * n0 + 17.17 * n1
                       - 0.0013 * n0 * n1 + 1485.8,
    "power_law":                                                # R^2 = 0.993
        lambda n0, n1: 67.5 * (max(n0, 1.0) ** 0.485) * (max(n1, 1.0) ** 0.444),
}


def _ceil_log(base, x):
    """ceil(log_base(x)) with a float-precision guard (log(8,2) -> 3, not 4)."""
    return max(1, math.ceil(math.log(max(2, int(x))) / math.log(max(2, int(base))) - 1e-9))


def predict_resources_kan(layers, layers_bitwidth, active_edges=None,
                          grid_size=None, spline_order=None,
                          n_add=None, model=None, rom_latency=1):
    """
    Predict FPGA resources for a KANELE KAN block (fitted models above).

    Args:
        layers:          [in_features, h1, (h2,) num_classes]
        layers_bitwidth: quantizer bitwidth per entry of `layers`
        active_edges:    post-pruning ROM count per KAN layer (None = dense)
        grid_size, spline_order: accepted for future refits (spline shape
            does not change ROM count — LUTs depend on the quantized input
            state space — but may affect achievable timing).
        n_add:           adder-tree fan-in (default: KAN_N_ADD global)
        model:           key into _KAN_LUT_MODELS (default: KAN_LUT_MODEL)
        rom_latency:     edge-ROM read latency, 1 (KANELE default) or 0 (async
                         distributed read, rtl/templates.set_kan_rom_latency:
                         -1 cycle per layer). Default 1 = the cost the
                         searches use (unchanged).
    """
    num_kan_layers = len(layers) - 1
    if active_edges is None:
        active_edges = [layers[i] * layers[i + 1] for i in range(num_kan_layers)]
    if n_add is None:
        n_add = KAN_N_ADD
    n_add = max(2, int(n_add))
    if model is None:
        model = KAN_LUT_MODEL

    # Bucket ROMs the way the fitted sweep's data was laid out: n0 = the
    # FIRST KAN layer's ROMs, n1 = all subsequent layers' (that is how
    # active_luts_per_layer fed the regression). The sweep ran at bitwidths
    # 8-8-6, so the buckets' fitted anchors are LUTCost(8,8)=40 (layer 0)
    # and LUTCost(8,6)=30 (later layers) — consistent with the fitted
    # coefficient ratio 21.74/17.59 ~ 40/30. Counts at other (X=in, Y=out)
    # bitwidths are rescaled by LUTCost(X,Y)/anchor, so the 8-8-6 point
    # reproduces the fit exactly and other widths scale by ROM size (exact
    # for the linear models, approximate for quadratic/interaction/power_law).
    n0 = n1 = 0.0
    for l in range(num_kan_layers):
        c = lut_cost(layers_bitwidth[l], layers_bitwidth[l + 1])
        if l == 0:
            n0 += float(active_edges[l]) * (c / lut_cost(8, 8))
        else:
            n1 += float(active_edges[l]) * (c / lut_cost(8, 6))

    luts = max(0.0, float(_KAN_LUT_MODELS[model](n0, n1)))

    # Timing. Period: fitted on 2-layer sweeps with h1 as the width
    # regressor; generalized to the widest hidden layer (identical for
    # 2-layer KANs, monotone extension for deeper ones — the term is small,
    # 0.0087 ns/neuron).
    h_eff = max(2, max(int(x) for x in layers[1:-1]))
    clk_ns = 0.7398 * math.log2(n_add) + 0.00868 * h_eff + 2.4309
    # Latency: the emitted RTL's accounting: per KAN layer one ROM-read
    # stage plus a registered adder tree of depth ceil(log_n_add(fan-in)),
    # plus one inter-layer register between consecutive layers. Dense fan-in
    # is the deterministic upper bound (pruning can only shrink a layer's
    # max fan-in).
    latency_cycles = sum(int(rom_latency) + _ceil_log(n_add, max(2, int(layers[l])))
                         for l in range(num_kan_layers)) + (num_kan_layers - 1)

    return {"LUTs": luts, "clk_ns": clk_ns,
            "n0": n0, "n1": n1, "n_add": n_add, "lut_model": model,
            "latency_cycles": latency_cycles,
            "latency_ns": latency_cycles * clk_ns, "type": "kan"}


# ===========================================================================
# Search objective — the ONE definition of the cost.
# de_kanele_multiqubit.compute_cost is a thin adapter over compute_cost()
# below. The terms that differ between cost variants are a *predictor set*
# (a dict):
#   kan(layers, layers_bitwidth, active_edges, grid_size, spline_order)
#       -> predict_resources_kan-style dict
#   mf_folded(flen, nf, s_m, s_n, in_bits, rmf_mul)   -> contribution dict
#   int_folded(flen, nf, s_m, s_n, in_bits)           -> contribution dict
#       contribution keys (all optional, summed per qubit): lut_ext, dsp_ext,
#       fold_delta, bank_luts; plus clk_ns (max over qubits)
#   encoder(num_features, feature_bw, in_bits)        -> dict (separate only)
#   encoder_dsps: bool — add the encoder's DSPs to the area
#   folded_enc_type: str — logged as info["enc_type"] for the folded path
# measured_predictors() (further below) is the production set; it adds
# "options", "argmax", "fold_exact", "final_area", "cycles_objective" and
# "meets_timing". current_predictors() is the legacy analytic set.
# ===========================================================================
def predict_resources_input_encoder(num_features, feature_bw, in_bits):
    """Standalone affine input encoder — analytic estimate (legacy "separate"
    realization only). Per feature: constant multiply (~2.5*W LUTs for a
    W-bit feature) + add + round/clip to the b-bit code (~b + 8 LUTs); two
    pipeline stages."""
    W = float(feature_bw)
    b = float(in_bits)
    luts = float(num_features) * (2.5 * W + b + 8.0)
    return {"LUTs": luts, "clk_ns": 2.0, "latency_cycles": 2, "type": "input_affine"}


def mf_folded_analytic(flen, nf, s_m, s_n, in_bits, rmf_mul):
    """Legacy folded-MF estimate: the plain-MF polynomial re-evaluated at the
    folded weight width (nominal +1 bit) plus an analytic delta (per-window
    preload mux + saturate). Superseded by the measured predictors."""
    w_w = max(1, 14 - s_m)
    spw = max(1, flen // nf)
    r = predict_resources_dp(flen, nf, w_w + 1, s_m, s_n)
    acc_w = (14 - s_m) + (w_w + 1) + max(1, (spw - 1).bit_length())
    return {"lut_ext": rmf_mul * float(r["LUTs"]),
            "dsp_ext": rmf_mul * float(r.get("DSPs", 0.0)),
            "fold_delta": rmf_mul * 2.0 * (acc_w + 8 + 4 * nf),   # [analytic]
            "clk_ns": float(r["clk_ns"])}


def int_folded_analytic(flen, nf, s_m, s_n, in_bits):
    """Legacy folded-integrator estimate: integrator polynomial + an analytic
    comparator bank (zero DSP). Superseded by the measured predictors."""
    spw = max(1, flen // nf)
    r = predict_resources_integrator(flen, nf, s_m, s_n)
    acc_w = (14 - s_m) + max(1, (spw - 1).bit_length())
    nb = (1 << in_bits) - 1
    return {"lut_ext": float(r["LUTs"]),
            "bank_luts": 2.0 * (nb * ((acc_w + 1) // 2) + (1 << in_bits)
                                + (nb * ((acc_w + 3) // 4) if nf > 1 else 0)),  # [analytic]
            "clk_ns": float(r["clk_ns"])}


def current_predictors(kan=None, n_add=None, model=None, encoder=None):
    """The legacy analytic predictor set (DE_MQ_COST_MODEL=legacy). `kan`
    defaults to predict_resources_kan with the given n_add / model."""
    if kan is None:
        def kan(layers, layers_bitwidth, active_edges=None, grid_size=None,
                spline_order=None):
            return predict_resources_kan(layers, layers_bitwidth, active_edges=active_edges,
                                         grid_size=grid_size, spline_order=spline_order,
                                         n_add=n_add, model=model)
    return {"kan": kan, "mf_folded": mf_folded_analytic, "int_folded": int_folded_analytic,
            "encoder": encoder or predict_resources_input_encoder, "encoder_dsps": False,
            "folded_enc_type": "folded_analytic"}


def compute_cost(result, weights, predictors, *, realization="folded", n_qubits=None,
                 window_end=500, t_s_ns=2.0, latency_target_ns=32.0, area_luts_only=False):
    """cost = w_fid*fid_pen + w_area*area_pen + w_l*l_pen — see _cost_one.

    If the predictor set has "options", every buildable implementation
    option of this design (buildable_options: n_add, ROM latency, argmax) is
    priced and the lowest-cost one is returned, with the choice logged in
    info["options"]. Fidelity is identical across options (bit-exact
    implementations of one trained model), so the pick trades area against
    latency only. Ties keep the first option listed."""
    kw = dict(realization=realization, n_qubits=n_qubits, window_end=window_end,
              t_s_ns=t_s_ns, latency_target_ns=latency_target_ns,
              area_luts_only=area_luts_only)
    options = predictors.get("options")
    if options is None:
        return _cost_one(result, weights, predictors, None, **kw)
    best, n_opt = None, 0
    for opt in options(result):
        c, info = _cost_one(result, weights, predictors, opt, **kw)
        n_opt += 1
        if best is None or c < best[0]:
            best = (c, info)
    best[1]["options_evaluated"] = n_opt
    return best


def _cost_one(result, weights, predictors, opt, *, realization, n_qubits, window_end,
              t_s_ns, latency_target_ns, area_luts_only):
    """One cost evaluation. opt = None (legacy sets) or an option dict.

    cost = w_fid*fid_pen + w_area*area_pen + w_l*l_pen.

    Area term = Area_equiv = LUTs + 32*DSPs — the reported paper metric
    (fix B2). area_luts_only=True reproduces the pre-B2 E2-era area (LUTs).

    realization (fix B3):
      "separate": per-qubit preproc (logged per_qubit_res) + standalone
        affine encoder + KAN; the encoder adds its pipeline cycles.
      "folded": the encoding folds into each qubit's preprocessor
        (predictors mf_folded / int_folded); no standalone encoder, 0 extra
        cycles.

    Latency (decision D1): decision latency = 1 preproc flush + encoder
    cycles + KAN pipeline + 1 argmax, at the slowest block's clock; effective
    latency additionally counts the acquisition window (window_end * t_s_ns).
    The objective uses decision latency / latency_target_ns.
    """
    w_fid, w_area, w_l = weights
    fidelity = max(1e-6, float(result["fidelity"]))
    fid_pen = (1 - fidelity) / (1 - 0.9)

    ks = result["kan_stats"]
    kan_kw = {} if opt is None else {k: opt[k] for k in ("n_add", "rom_latency") if k in opt}
    if opt is not None and "t2b" in opt:
        kan_kw["t2b"] = opt["t2b"]
    # exact KAN cycles from the active fan-in: MEASURED predictor only — the
    # legacy predictors must stay bit-identical (a3's contract)
    final = bool(predictors.get("final_area")) and opt is not None
    if predictors["kan"] in (predict_kan_measured, predict_kan_final) and ks.get("max_fan_in") is not None:
        kan_kw["max_fan_in"] = ks["max_fan_in"]
    if final:
        kan_kw["area_features"] = ks.get("area_features")
    kan_pred = predictors["kan"](ks["layers"], ks["layers_bitwidth"],
                                 active_edges=ks.get("active_edges"),
                                 grid_size=ks.get("grid_size"),
                                 spline_order=ks.get("spline_order"), **kan_kw)
    oob = list(kan_pred.get("oob", ()))
    in_bits = int(ks["layers_bitwidth"][0])

    pre = result["preproc"]
    flen = int(pre["sig_length"])
    nq = len(pre["num_filter"]) if n_qubits is None else int(n_qubits)
    fold_delta = bank_luts = 0.0
    fold = result.get("fold") if predictors.get("fold_exact") else None
    if realization == "folded":
        lut_ext = dsp_ext = 0.0
        clk_ext = 0.0
        ft_all = pre.get("filt_type") or [2] * nq
        sn_all = pre.get("post_shift") or [0] * nq
        for k in range(nq):
            s_m = int(pre["pre_shift"][k])
            s_n = int(sn_all[k])
            nf = int(pre["num_filter"][k])
            if ft_all[k] == 2:
                mul = 2 if pre["use_rmf"][k] else 1
                if final:
                    if fold is None:
                        raise ValueError("final predictors need result['fold'] (the exact fold)")
                    c = predictors["mf_folded"](flen, nf, s_m, s_n, in_bits, mul, fold_entries=fold[k])
                elif fold is None:
                    c = predictors["mf_folded"](flen, nf, s_m, s_n, in_bits, mul)
                else:
                    mf_f, rmf_f = fold[k]
                    wp_pair = (tuple(mf_f[:2]), None if rmf_f is None else tuple(rmf_f[:2]))
                    c = predictors["mf_folded"](flen, nf, s_m, s_n, in_bits, mul,
                                                wp_pair=wp_pair)
                    if 2 in (mf_f[2], (rmf_f or [0, 0, 1])[2]):
                        oob.append(f"fold:q{k} tier-2 fold (approximate)")
            else:
                c = predictors["int_folded"](flen, nf, s_m, s_n, in_bits)
            if "lut_ext" in c:
                lut_ext += c["lut_ext"]
            if "dsp_ext" in c:
                dsp_ext += c["dsp_ext"]
            if "fold_delta" in c:
                fold_delta += c["fold_delta"]
            if "bank_luts" in c:
                bank_luts += c["bank_luts"]
            clk_ext = max(clk_ext, c["clk_ns"])
            oob += c.get("oob", ())
        enc_luts = fold_delta + bank_luts
        enc_cycles = 0
        enc_clk = clk_ext
        enc_type = predictors["folded_enc_type"]
    else:
        lut_ext = sum(float(r["LUTs"]) for r in result["per_qubit_res"])
        dsp_ext = sum(float(r.get("DSPs", 0.0)) for r in result["per_qubit_res"])
        clk_ext = max(float(r["clk_ns"]) for r in result["per_qubit_res"])
        if predictors["encoder"] is None:
            raise ValueError("this predictor set prices the folded realization only")
        enc = predictors["encoder"](result["kan_input_size"],
                                    max(result["feature_bw_q"]), in_bits)
        if predictors["encoder_dsps"]:
            dsp_ext += float(enc["DSPs"])
        enc_luts = float(enc["LUTs"])
        enc_cycles = int(enc["latency_cycles"])
        enc_clk = float(enc["clk_ns"])
        enc_type = enc["type"]

    clk_modules = max(clk_ext, enc_clk, kan_pred["clk_ns"])
    clk_ns = clk_modules
    total_luts = lut_ext + enc_luts + kan_pred["LUTs"]
    arg_luts = 0.0
    arg_info = None
    if opt is None:
        arg_cycles = 1
    else:
        clk_ns = max(clk_ext, kan_pred["clk_ns"])
        if final:
            arg_info = predictors["argmax"](int(ks["layers"][-1]), int(ks["layers_bitwidth"][-1]), opt,
                                            kan_lut=kan_pred["LUTs"])
        elif predictors.get("cycles_objective"):
            arg_info = predictors["argmax"](int(ks["layers"][-1]), int(ks["layers_bitwidth"][-1]), opt)
        else:
            arg_info = predictors["argmax"](int(ks["layers"][-1]),
                                            int(ks["layers_bitwidth"][-1]), clk_ns, opt,
                                            other_cycles=1 + enc_cycles
                                            + int(kan_pred["latency_cycles"]))
        arg_cycles = int(arg_info["latency_cycles"])
        arg_luts = float(arg_info["LUTs"])
        total_luts = total_luts + arg_luts
        clk_ns = max(clk_ns, float(arg_info["clk_ns"]))
        oob.extend(arg_info["oob"])
    area_equiv = total_luts + 32.0 * dsp_ext
    area_norm = 10000.0 if opt is None else AREA_NORM_LUT
    area_pen = (total_luts if area_luts_only else area_equiv) / area_norm
    cycles_total = 1 + enc_cycles + int(kan_pred["latency_cycles"]) + arg_cycles
    cycles_obj = bool(predictors.get("cycles_objective")) and opt is not None
    if cycles_obj:
        meets = bool(arg_info["meets"]) if final else bool(predictors["meets_timing"](clk_ns))
        if final and total_luts > FINAL_MAX_CHAIN_LUT:
            meets = False
        latency = QICK_PERIOD_NS * cycles_total
    else:
        latency = clk_ns * cycles_total
    effective_latency_ns = window_end * t_s_ns + latency
    l_pen = latency / latency_target_ns

    cost = w_fid * fid_pen + w_area * area_pen + w_l * l_pen
    if cycles_obj and not meets:
        cost += TIMING_FAIL_COST
    info = {
        "fid_pen": fid_pen, "area_pen": area_pen, "latency_pen": l_pen,
        "realization": realization, "enc_type": enc_type,
        "total_LUTs_extractor": lut_ext, "total_DSPs_extractor": dsp_ext,
        "total_LUTs_encoder": enc_luts, "total_LUTs_kan": kan_pred["LUTs"],
        "fold_delta_LUTs": fold_delta, "bank_LUTs": bank_luts,
        "total_LUTs": total_luts, "area_equiv": area_equiv,
        "clk_ns_preproc_worst": clk_ext, "clk_ns_kan": kan_pred["clk_ns"],
        "clk_ns": clk_ns, "cycles_total": cycles_total, "total_latency": latency,
        "decision_latency_cycles": cycles_total,
        "decision_latency_ns": latency,
        "effective_latency_ns": effective_latency_ns,
        "kan_n0": kan_pred["n0"], "kan_n1": kan_pred["n1"],
        "kan_lut_model": kan_pred["lut_model"],
        "per_qubit_fidelity": result.get("per_qubit_fidelity"),
        "joint_accuracy": result.get("joint_accuracy"),
        "n_qubits": nq,
    }
    if fold is not None:
        info["fold"] = fold
    if opt is not None:
        info["options"] = dict(opt)
        info["argmax"] = {"levels_per_stage": arg_info["levels_per_stage"],
                          "cycles": arg_cycles, "LUTs": arg_luts,
                          "clk_ns": arg_info["clk_ns"]}
        info["clk_ns_modules_5ns"] = clk_modules
        info["clock_tighten_ratio"] = CLOCK_TIGHTEN_RATIO
        info["latency_target_ns"] = latency_target_ns
        info["out_of_box"] = sorted(set(oob))
        info.update(kan_pred.get("info", {}))
    if cycles_obj:
        info["objective"] = f"exact cycles x {QICK_PERIOD_NS} ns + {TIMING_FAIL_COST:g} x [not meets the target clock]"
        info["meets_timing_qick"] = meets
        info["timing_penalty"] = 0.0 if meets else TIMING_FAIL_COST
        info["predicted_period_ns"] = clk_ns
        info["qick_period_ns"] = QICK_PERIOD_NS
        info["timing_predictor"] = getattr(predictors["meets_timing"], "__name__", "?")
    if final:
        info["area_model"] = "additive KAN + sum(MF) + argmax row (+32 x DSP)"
        info["argmax_option"] = arg_info["option"]
        info["timing_guard_band_ns"] = float(final_fit()["timing"]["delta"])
        info["size_limit_LUTs"] = FINAL_MAX_CHAIN_LUT
        info["over_size_limit"] = bool(total_luts > FINAL_MAX_CHAIN_LUT)
    return cost, info


# Predictors fitted to out-of-context Vivado implementation results.=================================

# Interim KAN area: ROM/64, per-neuron, E*[n_add==2] and a last-layer adder
# term; fitted on real (trained) KAN cores only.
KAN_LUT_V10 = (0.6095, 4.256, 3.3047, 2.4233)
# Interim KAN clock on the 3.0 ns basis (achievable floor, no tighten ratio):
#   clk = k0 + k1*[rom_latency==0] + k2*max(0, hidden_bits-6) + k3*log2(E)
#         + k4*log2(max(2, width of the layer after hidden 1)) + k5*log2(n_add)
#         + k6*[rom_latency==0]*kan_layer_depth(layers[0], n_add)
KAN_CLK_3NS = (-0.4345, 0.1665, 0.1139, 0.0891, 0.1896, 0.4727, -0.0164)
KAN_BOX = {"in": (10, 60), "h1": (8, 64), "in_bits": (6, 8), "hid_bits": (4, 8),
           "edges": (142, 4536), "n_add": (2, 3, 4, 6)}
# >2-class argmax: the emitted comparator tree (rtl/templates.emit_argmax_sv)
# measured at 32 and 2 classes, output widths 6 and 8, levels-per-stage
# 0/1/2/3/5. Rows are (levels_per_stage, cycles, LUTs, clk_ns). Depth buys
# clock and costs cycles; LUTs barely move with depth. Clocks are the best
# period achieved at a constraint near it wherever such a run exists (a 5 ns
# constraint overstates the achievable period).
ARGMAX_MEASURED = {
    # The two rows that bind carry the mean in-chain floor of the worst path
    # ending in the argmax across the measured chains of that type.
    (32, 6): ((0, 0, 305.0, 3.322),    # in-chain floors, 3 chains
              (5, 1, 305.0, 3.216),    # in-chain floors, 3 chains
              (3, 2, 240.0, 2.395),    # tightened reading, validated in-chain
              (2, 3, 289.0, 2.012),    # 5 ns reading (upper bound)
              (1, 5, 238.0, 1.114)),   # 5 ns reading (upper bound)
    (32, 8): ((0, 0, 429.0, 4.676), (5, 1, 456.0, 4.503), (3, 2, 362.0, 3.424),
              (2, 3, 378.0, 2.628), (1, 5, 262.0, 1.252)),   # all 5 ns readings
    (2, 6): ((0, 0, 3.0, 1.403), (1, 1, 3.0, 1.403)),        # 5 ns; never binds
}
# (classes, width) whose rows carry tightened clocks; everything else is a
# 5 ns upper bound and is scaled by CLOCK_TIGHTEN_RATIO to match.
ARGMAX_TIGHT_MEASURED = {(32, 6)}

# Achieved period / 5 ns-constrained reading, measured by re-running the same
# netlists at tight constraints (9 modules, spread 0.694-0.907). Applied to the
# argmax rows that are 5 ns readings; the legacy objective does not use it.
CLOCK_TIGHTEN_RATIO = 0.8031


def kan_layer_depth(max_fan_in, n_add):
    """Registered adder-tree depth of one KAN layer — the exact expression
    KANELE uses (same as rtl/templates.kan_layer_depth)."""
    return math.ceil(math.log(max_fan_in, n_add)) if max_fan_in > 1 else 1


def kan_cycles(fan_ins, n_add, rom_latency, t2b):
    """KAN cycles as the emitter counts them (rtl/templates.kan_latency /
    t2b_latency). Parallel: input -> output. T2b: last window -> output
    (layer 0 = ROM read + one accumulate register, which is also the
    inter-layer register). fan_ins: per KAN layer, max ACTIVE fan-in into one
    output channel (exact; the dense fan-in is only an upper bound)."""
    if not t2b:
        return sum(rom_latency + kan_layer_depth(m, n_add) for m in fan_ins) + len(fan_ins) - 1
    rest = sum(rom_latency + kan_layer_depth(m, n_add) for m in fan_ins[1:]) + len(fan_ins) - 2
    return rom_latency + 1 + rest


def predict_kan_measured(layers, layers_bitwidth, active_edges=None, grid_size=None,
                         spline_order=None, n_add=2, rom_latency=1, t2b=False, max_fan_in=None):
    """KAN core: LUTs (model D), clock (new fit), exact cycles. T2b is priced
    at the parallel core's LUTs and clock."""
    L = len(layers) - 1
    dense = [int(layers[l]) * int(layers[l + 1]) for l in range(L)]
    act = [int(a) for a in active_edges] if active_edges is not None else dense
    bw = [int(b) for b in layers_bitwidth]
    E = float(sum(act))
    rom_kbits = sum(act[l] * (2 ** bw[l]) * bw[l + 1] for l in range(L)) / 1000.0
    # Area model: ROM/64 + per-neuron + n_add-2 edge term.
    rom64 = rom_kbits * 1000.0 / 64.0
    neur = float(sum(int(layers[l + 1]) * bw[l + 1] for l in range(L)))
    last = int(layers[-1]) * bw[-1] * math.log2(max(2.0, act[-1] / max(1, int(layers[-1]))))
    a, b, c, d_l = KAN_LUT_V10
    luts = a * rom64 + b * neur + c * E * (1.0 if n_add == 2 else 0.0) + d_l * last
    k = KAN_CLK_3NS
    fo = int(layers[2]) if len(layers) > 2 else 2
    hid = max(bw[1:-1]) if L > 1 else bw[0]
    r0 = 1.0 if rom_latency == 0 else 0.0
    clk = (k[0] + k[1] * r0 + k[2] * max(0, hid - 6)
           + k[3] * math.log2(max(2.0, E)) + k[4] * math.log2(max(2, fo)) + k[5] * math.log2(n_add)
           + k[6] * r0 * kan_layer_depth(int(layers[0]), n_add))
    # Exact cycles from per-layer max active fan-in.
    oob = []
    if max_fan_in is not None:
        assert len(max_fan_in) == L, (max_fan_in, layers)
        cyc = kan_cycles([int(m) for m in max_fan_in], n_add, rom_latency, t2b)
    else:
        cyc = kan_cycles([int(layers[l]) for l in range(L)], n_add, rom_latency, t2b)
        oob.append("kan:cycles from dense fan-in")
    bx = KAN_BOX
    for name, v in (("in", int(layers[0])), ("h1", int(layers[1])), ("in_bits", bw[0]),
                    ("hid_bits", bw[1]), ("edges", E)):
        if not bx[name][0] <= v <= bx[name][1]:
            oob.append(f"kan:{name}={v:g} outside {bx[name]}")
    if t2b:
        oob.append("kan:t2b priced at parallel LUTs/clock")
    return {"LUTs": max(0.0, luts), "clk_ns": max(0.5, clk), "latency_cycles": cyc,
            "n0": None, "n1": None, "n_add": n_add, "lut_model": "v10_4term_real45",
            "type": "kan_measured", "oob": oob,
            "info": {"kan_rom_kbits": rom_kbits, "kan_edges": E}}


def kan_table_features(layers_bitwidth, truth_tables):
    """Table-content KAN area features from truth tables."""
    bw = [int(b) for b in layers_bitwidth]
    romc = trans = 0
    act = [0] * (len(bw) - 1)
    for key in sorted(truth_tables):
        t = truth_tables[key]
        if not t["acive"]:
            continue
        L = int(key.split("_")[0])
        act[L] += 1
        ob = bw[L + 1]
        v = np.clip(np.asarray(t["values_int"], dtype=np.int64), -(1 << (ob - 1)), (1 << (ob - 1)) - 1) & ((1 << ob) - 1)
        for j in range(ob):
            bit = (v >> j) & 1
            if bit.min() == bit.max():
                continue
            trans += int(np.abs(np.diff(bit)).sum())
            romc += len({bytes(bit[s:s + 64].astype(np.uint8)) for s in range(0, len(bit), 64)
                         if bit[s:s + 64].min() != bit[s:s + 64].max()})
    return {"ROMC": float(max(romc, 1)), "TRANS": float(max(trans, 1)), "active_edges": act}


def mf_rom_features(wf_i, wf_q, weight_w):
    """Table-content features of one folded-MF instance's two weight ROMs (I, Q:
    n_used words of W' bits each, two's complement — the .mem the emitter
    writes, templates.write_weight_mem): ROMC = distinct non-constant 64-entry
    slices over every non-constant bit column, TRANS = 0<->1 transitions along
    the address. Same construction as kan_table_features."""
    W = int(weight_w)
    romc = trans = 0
    for w in (wf_i, wf_q):
        v = np.asarray(w, dtype=np.int64) & ((1 << W) - 1)
        for j in range(W):
            bit = (v >> j) & 1
            if bit.min() == bit.max():
                continue
            trans += int(np.abs(np.diff(bit)).sum())
            romc += len({bytes(bit[s:s + 64].astype(np.uint8)) for s in range(0, len(bit), 64)
                         if bit[s:s + 64].min() != bit[s:s + 64].max()})
    return {"MROMC": float(max(romc, 1)), "MTRANS": float(max(trans, 1))}


def kan_final_features(layers, layers_bitwidth, truth_tables, grid_size, spline_order):
    """EVERY feature of the final KAN area predictor: table content
    (ROMC, TRANS — kan_table_features) + structure from the pruning mask (the
    truth tables' active flags: per-layer edges, exact per-neuron adder trees)
    + the grid / spline-order genes. One function for the fit,
    the search and the emitter."""
    f = kan_area_features(layers, layers_bitwidth, truth_tables)
    L, bw = [int(x) for x in layers], [int(b) for b in layers_bitwidth]
    n = len(L) - 1
    fan = [[0] * L[l + 1] for l in range(n)]
    for key, t in truth_tables.items():
        if t["acive"]:
            l, _, o = (int(x) for x in key.split("_"))
            fan[l][o] += 1
    act = f["active_edges"]
    rom = [act[l] * bw[l + 1] * max(1, 2 ** bw[l] // 64) for l in range(n)]
    add = [sum(max(0, fi - 1) * (bw[l + 1] + math.ceil(math.log2(max(2, fi)))) for fi in fan[l]) for l in range(n)]
    f.update(ROM=float(sum(rom)), ROM0=float(rom[0]), ROMr=float(sum(rom[1:]) + 1),
             E=float(sum(act)), NEUR=float(sum(L[l + 1] * bw[l + 1] for l in range(n))),
             ADD=float(sum(add) + 1), ADDL=float(add[-1] + 1),
             NN=float(sum(sum(1 for fi in fan[l] if fi > 0) for l in range(n))),
             MAXFAN=float(max(max(fan[l]) for l in range(n))), FANLAST=float(max(fan[-1])),
             grid=float(grid_size), order=float(spline_order), inb=float(bw[0]), hid=float(bw[1]),
             nl=float(n), keep=sum(act) / sum(L[l] * L[l + 1] for l in range(n)), cls=float(L[-1]),
             n0=float(L[0]), h1=float(L[1]))
    return f


def mf_final_features(n_used, nf, s_m, in_bits, weight_w, S2, acc_w, mromc, mtrans):
    """EVERY feature of the final folded-MF area predictor (one instance): the
    exact fold (W', S', ACCW — templates.folded_acc_width on the fold's weights
    and preloads) + the weight-ROM content (mf_rom_features)."""
    n_used, nf, s_m, W, ACCW = int(n_used), int(nf), int(s_m), int(weight_w), int(acc_w)
    spw = max(1, n_used // nf)
    return {"N": float(n_used), "Wp": float(W), "ACCW": float(ACCW), "NF": float(nf), "b": float(in_bits),
            "sw": float(14 - s_m), "S2": float(S2), "rom": 2.0 * n_used * W / 64.0, "acc2": 2.0 * ACCW,
            "nfb": float(nf * int(in_bits)), "lspw": math.log2(max(2, spw)),
            "MROMC": float(mromc), "MTRANS": float(mtrans)}


# Deployment targets. The defaults are the paper's: QICK's 307.2 MHz clock on the ZCU216's
# xczu49dr-ffvf1760-2-e, with the cost models fitted to post-route results on that part.
# Each one can be set from the environment (configs/*.env set them all).
def _env_float(name, default):
    v = os.environ.get(name, "")
    return float(v) if v.strip() else float(default)


FINAL_FIT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),          # part-specific fit;
                              os.environ.get("QK_COST_FIT") or "fits/final_area_v12f.json")   # relative = repo
TARGET_PART = os.environ.get("QK_PART") or "xczu49dr-ffvf1760-2-e"   # the part FINAL_FIT_PATH was fitted on
AREA_NORM_LUT = _env_float("QK_AREA_NORM", 25000.0)      # LUT-equivalents that count 1.0 in the objective
_FINAL_FIT = None


def final_fit():
    """The final-configuration fit (fits/final_area_v12f.json)."""
    global _FINAL_FIT
    if _FINAL_FIT is None:
        with open(FINAL_FIT_PATH) as fh:
            _FINAL_FIT = json.load(fh)
    return _FINAL_FIT


def hybrid_eval(m, feats):
    """Power law x exp(gradient-boosted residual), both on log features
    (raw for the small integer genes / fractions in m["raw_feats"]). The trees
    are sklearn's, exported as arrays; float32 feature compare as sklearn."""
    raw = set(m["raw_feats"])
    lx = lambda k: float(feats[k]) if k in raw else math.log(max(float(feats[k]), 1e-6))  # noqa: E731
    base = m["base_coef"][0] + sum(c * lx(k) for c, k in zip(m["base_coef"][1:], m["base_feats"]))
    x = np.array([lx(k) for k in m["all_feats"]], dtype=np.float32)
    g = m["gbr"]
    s = g["init"]
    for t in g["trees"]:
        n = 0
        while t["left"][n] != -1:
            n = t["left"][n] if x[t["feature"][n]] <= t["threshold"][n] else t["right"][n]
        s += g["lr"] * t["value"][n]
    return math.exp(base + s)


def kan_area_features(layers, layers_bitwidth, truth_tables):
    """Every feature of the final KAN area model: ROMC, TRANS (table content)
    + EB (adder-tree input bits) + NEURF (per-neuron adder width x log2 fan)."""
    f = kan_table_features(layers_bitwidth, truth_tables)
    act, bw = f["active_edges"], [int(b) for b in layers_bitwidth]
    n = len(layers) - 1
    f["EB"] = float(sum(act[l] * bw[l + 1] for l in range(n)))
    f["NEURF"] = float(sum(int(layers[l + 1]) * bw[l + 1] * math.log2(max(2.0, act[l] / max(1, int(layers[l + 1]))))
                           for l in range(n)))
    return f


# ---------------------------------------------------------------------------
# Interim folded-MF predictors, fitted on a 465-design instance sweep at a
# 3.0 ns goal clock; clk_ns is the best-achievable floor (no
# CLOCK_TIGHTEN_RATIO). Area CV 1.74 %, clock CV 3.6 %.
FMF_V9_LUT = {"rom": 1.669, "fabm": 3.949, "acc2": 1.950, "nfb": 0.896, "const": -21.016}
FMF_V9_CLK = {"const": 2.2810, "fabm": 0.0075, "s2": 0.0131}
FMF_V9_S2 = 16          # the fold's baseline scale; Wp = (14 - s_m) + 3 at S2=16


def mf_folded_v9(flen, nf, s_m, s_n, in_bits, rmf_mul, wp_pair=None):
    """Folded matched-filter resource and timing prediction."""
    assert int(s_n) == 0, "s_n must be 0"
    spw = max(1, int(flen) // max(1, int(nf)))
    n_used = spw * int(nf)
    sw = 14 - int(s_m)
    oob = []
    if int(nf) > 5 or not 2 <= int(s_m) <= 9 or not 400 <= n_used <= 500:
        oob.append(f"mf_folded_v9:point (N={n_used}, N_F={nf}, s_m={s_m}) outside the v9 box")
    if wp_pair is None:
        lut, fab, clk = _fmf_v9_instance(n_used, spw, nf, sw, in_bits, sw + 3, FMF_V9_S2)
        if rmf_mul > 1:
            oob.append("mf_folded:RMF priced as 2 instances (unmeasured)")
        return {"lut_ext": max(0.0, lut) * rmf_mul, "dsp_ext": (0.0 if fab else 2.0) * rmf_mul,
                "clk_ns": clk, "oob": oob}
    insts = [wp_pair[0]] + ([wp_pair[1]] if wp_pair[1] is not None else [])
    assert len(insts) == rmf_mul, "wp_pair must carry an RMF entry iff use_rmf"
    lut_t = dsp_t = clk_t = 0.0
    for Wp, S2 in insts:
        lut, fab, clk = _fmf_v9_instance(n_used, spw, nf, sw, in_bits, int(Wp), int(S2))
        lut_t += max(0.0, lut)
        dsp_t += 0.0 if fab else 2.0
        clk_t = max(clk_t, clk)
    if rmf_mul > 1:
        oob.append("mf_folded:RMF priced as a second instance at its own W′ (unmeasured)")
    return {"lut_ext": lut_t, "dsp_ext": dsp_t, "clk_ns": clk_t, "oob": oob}


def _fmf_v9_instance(n_used, spw, nf, sw, in_bits, Wp, S2):
    """One folded-MF instance at fold width Wp / scale S2 -> (LUT, fab, clk)."""
    acc = sw + Wp + clog2_int(spw)
    fab = 1.0 if (Wp <= 10 or sw <= 5) else 0.0
    rom = 2.0 * n_used * Wp / 64.0
    c, k = FMF_V9_LUT, FMF_V9_CLK
    lut = (c["rom"] * rom + c["fabm"] * fab * sw * Wp + c["acc2"] * 2 * acc
           + c["nfb"] * int(nf) * int(in_bits) + c["const"])
    clk = k["const"] + k["fabm"] * fab * sw * Wp + k["s2"] * S2
    return lut, fab, clk


# Folded matched filter calibration on fit split.
# then read off the folded weights themselves, so nothing is estimated.
FOLD_CAL_N = 20000         # calibration shots (< 3 % of an evaluation's cost)
FOLD_CAL_SEED = 33


def _golden():
    """rtl/golden.py (numpy-only golden models) — home of fold_scan_s2."""
    import sys as _sys
    rtl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rtl")
    if rtl not in _sys.path:
        _sys.path.insert(0, rtl)
    import golden
    return golden


def _templates():
    """rtl/templates.py — folded_acc_width / SAMPLE_IN_W (the emitter's sizing)."""
    _golden()                                    # puts rtl/ on sys.path
    import templates
    return templates


def fold_calibration_indices(n_fit):
    """Rows of the fit split that calibrate every fold's S' (emitter and
    search alike): FOLD_CAL_N of them, seeded, sorted."""
    rng = np.random.default_rng(FOLD_CAL_SEED)
    n = min(int(FOLD_CAL_N), int(n_fit))
    return np.sort(rng.choice(int(n_fit), size=n, replace=False))


def fold_thresholds(a_cf, b_cf, b_in):
    """The float64 threshold table (F, 2^b - 1): code = #{j : x >= T_j}, with
    T_j = ceil((j - 1/2 - b_cf) / a_cf) — the trained input quantizer in the
    feature's integer units (the emitter's `th`). Non-decreasing: coincident
    thresholds are unreachable codes (exact in hardware)."""
    ks = np.arange(1, (1 << int(b_in)), dtype=np.float64)
    th = np.ceil((ks[None, :] - 0.5 - np.asarray(b_cf)[:, None])
                 / np.asarray(a_cf)[:, None]).astype(np.int64)
    assert (np.diff(th, axis=1) >= 0).all()
    return th


def fold_groups(X_cal_perq, F_cal, preproc, norm_weights, a_cf, b_cf, b_in):
    """Fold every MF/RMF group of a design on the calibration shots.

    X_cal_perq: per qubit (n_cal, T, 2) raw shots; F_cal: their extractor
    features (n_cal, F); norm_weights(k, rmf) -> the max-normalized (w_I, w_Q)
    over the signal window (what the extractor quantizes); a_cf / b_cf: the
    input affine in code units (train_kanele.input_affine_codes).
    Returns one dict per group in the extractor's feature order: k, kind,
    f0, f1, and the fold_scan_s2 result (S2, tier, W, wfI, wfQ, P, agree,
    maxd) on the calibration shots."""
    fold_scan_s2 = _golden().fold_scan_s2
    th = fold_thresholds(a_cf, b_cf, b_in)
    codes = np.stack([np.searchsorted(th[f], F_cal[:, f], side="right")
                      for f in range(th.shape[0])], axis=1)
    start, flen = int(preproc["sig_start"]), int(preproc["sig_length"])
    out, f = [], 0
    for k, nf in enumerate(preproc["num_filter"]):
        nf, s_m = int(nf), int(preproc["pre_shift"][k])
        n_used = max(1, flen // nf) * nf
        X_win = X_cal_perq[k][:, start:start + n_used, :]
        for rmf in ((False, True) if preproc["use_rmf"][k] else (False,)):
            w_I, w_Q = norm_weights(k, rmf)
            qI = quantize_weights(w_I, 14 - s_m)[:n_used].astype(np.float64)
            qQ = quantize_weights(w_Q, 14 - s_m)[:n_used].astype(np.float64)
            sl = slice(f, f + 2 * nf)
            fold = fold_scan_s2(X_win, s_m, qI, qQ, a_cf[sl], b_cf[sl], codes[:, sl], int(b_in), nf)
            T = _templates()
            wmax = max(np.abs(fold["wfI"]).max(), np.abs(fold["wfQ"]).max())
            acc_w = T.folded_acc_width(n_used // nf, T.SAMPLE_IN_W - s_m, wmax, np.abs(fold["P"]).max())
            rom = mf_rom_features(fold["wfI"], fold["wfQ"], fold["W"])
            out.append(dict(k=k, kind="rmf" if rmf else "mf", f0=f, f1=f + 2 * nf, n_used=n_used, nf=nf,
                            s_m=s_m, acc_w=int(acc_w), **rom, **fold))
            f += 2 * nf
    assert f == len(a_cf), f"{len(a_cf)} slopes for {f} extractor features"
    return out


def fold_result(groups, n_qubits):
    """Pack group fold information into per-qubit results."""
    out = [[None, None] for _ in range(int(n_qubits))]
    for g in groups:
        out[g["k"]][0 if g["kind"] == "mf" else 1] = [int(g["W"]), int(g["S2"]), int(g["tier"]), int(g["acc_w"]),
                                                      float(g["MROMC"]), float(g["MTRANS"])]
    return out


def _int_excised(*a, **kw):
    raise RuntimeError("integrator qubits are not supported: every qubit is a "
                       "(folded) matched filter")


def clog2_int(v):
    v = int(v)
    return 1 if v <= 1 else int(math.ceil(math.log2(v)))


def _achievable(clk, key_c, key_w):
    """An argmax row's clock as an achievable period."""
    return clk if (key_c, key_w) in ARGMAX_TIGHT_MEASURED else CLOCK_TIGHTEN_RATIO * clk


def argmax_levels(n_classes):
    """Comparator levels of emit_argmax_sv."""
    return max(1, (int(n_classes) - 1).bit_length())


def argmax_measured(n_classes, out_bits, clk_budget_ns, opt, other_cycles=None):
    """Measured argmax latency and resource estimation."""
    lv = argmax_levels(n_classes)
    key_c = 2 if int(n_classes) <= 2 else 32
    key_w = 6 if int(out_bits) <= 6 else 8
    oob = []
    if key_c == 2:
        comb = bool(opt.get("comb_argmax"))
        lvl, _, luts, clk = ARGMAX_MEASURED[(2, 6)][0 if comb else 1]
        if int(out_bits) > 6:
            oob.append(f"argmax:2-class measured only at width 6 (out_bits={out_bits})")
        return {"latency_cycles": 0 if comb else 1, "LUTs": luts,
                "clk_ns": _achievable(clk, 2, 6), "levels_per_stage": lvl, "oob": oob}
    if int(n_classes) not in (2, 32):
        oob.append(f"argmax:{n_classes} classes priced off the 32-class rows (upper bound)")
    if int(out_bits) > 8:
        oob.append(f"argmax:out_bits={out_bits} above the measured width 8")
    rows = list(ARGMAX_MEASURED[(key_c, key_w)])
    if not opt.get("comb_argmax"):
        rows = [r for r in rows if r[0] > 0]
    rows = sorted(rows, key=lambda r: r[1])
    if (key_c, key_w) not in ARGMAX_TIGHT_MEASURED:
        oob.append(f"argmax:{key_c}-class width {key_w} clocks are 5 ns readings (upper bounds)")
    if other_cycles is not None:
        pick = min(rows, key=lambda r: ((other_cycles + r[1])
                                        * max(clk_budget_ns, _achievable(r[3], key_c, key_w)),
                                        _achievable(r[3], key_c, key_w)))
        if _achievable(pick[3], key_c, key_w) > clk_budget_ns:
            oob.append(f"argmax:the picked tree raises the design clock to "
                       f"{_achievable(pick[3], key_c, key_w):.3f} ns (budget {clk_budget_ns:.3f})")
    else:
        pick = next((r for r in rows if _achievable(r[3], key_c, key_w) <= clk_budget_ns), None)
        if pick is None:
            pick = min(rows, key=lambda r: r[3])
            oob.append(f"argmax:no measured depth fits {clk_budget_ns:.3f} ns; "
                       f"the argmax sets the clock at {_achievable(pick[3], key_c, key_w):.3f} ns")
    if pick[0] == 5 and key_c == 32:
        oob.append("argmax:the 1-cycle tree's clock is an unmeasured composition")
    lvl, _, luts, clk = pick
    cyc = 0 if lvl == 0 else -(-lv // lvl)
    return {"latency_cycles": cyc, "LUTs": luts, "clk_ns": _achievable(clk, key_c, key_w),
            "levels_per_stage": lvl, "oob": oob}


QICK_PERIOD_NS = _env_float("QK_CLOCK_NS", 3.255)     # target clock period; 3.255 ns = QICK's 307.2 MHz
TIMING_FAIL_COST = 1000.0


def meets_timing_interim(period_ns):
    """Binary timing predictor for interim clock estimates."""
    return float(period_ns) <= QICK_PERIOD_NS


def argmax_qick(n_classes, out_bits, opt, meets=meets_timing_interim):
    """Argmax depth selection for target clock timing."""
    lv = argmax_levels(n_classes)
    key_c = 2 if int(n_classes) <= 2 else 32
    key_w = 6 if int(out_bits) <= 6 else 8
    oob = []
    if key_c == 2:
        comb = bool(opt.get("comb_argmax"))
        lvl, _, luts, clk = ARGMAX_MEASURED[(2, 6)][0 if comb else 1]
        return {"latency_cycles": 0 if comb else 1, "LUTs": luts, "clk_ns": _achievable(clk, 2, 6),
                "levels_per_stage": lvl, "meets": meets(_achievable(clk, 2, 6)), "oob": oob}
    if int(n_classes) != 32:
        oob.append(f"argmax:{n_classes} classes priced off the 32-class rows (upper bound)")
    rows = list(ARGMAX_MEASURED[(key_c, key_w)])
    if not opt.get("comb_argmax"):
        rows = [r for r in rows if r[0] > 0]
    cyc = lambda r: 0 if r[0] == 0 else -(-lv // r[0])            # noqa: E731
    rows = sorted(rows, key=lambda r: (cyc(r), _achievable(r[3], key_c, key_w)))
    pick = next((r for r in rows if meets(_achievable(r[3], key_c, key_w))), None)
    if pick is None:
        pick = min(rows, key=lambda r: _achievable(r[3], key_c, key_w))
        oob.append("argmax:no measured depth is predicted to meet the QICK clock")
    lvl, _, luts, clk = pick
    return {"latency_cycles": cyc(pick), "LUTs": luts, "clk_ns": _achievable(clk, key_c, key_w),
            "levels_per_stage": lvl, "meets": meets(_achievable(clk, key_c, key_w)), "oob": oob}


FINAL_MAX_CHAIN_LUT = _env_float("QK_MAX_LUT", 50000.0)   # largest pipeline the timing model is trusted for


def final_meets_timing(period_ns):
    """Predicted chain period within the guard band of the target period."""
    t = final_fit()["timing"]
    return float(period_ns) <= QICK_PERIOD_NS - float(t["delta"])


def predict_kan_final(layers, layers_bitwidth, active_edges=None, grid_size=None, spline_order=None,
                      n_add=4, rom_latency=0, t2b=False, max_fan_in=None, area_features=None):
    """Final KAN core LUT and cycle prediction from truth table features."""
    if area_features is None:
        raise ValueError("final KAN predictor needs kan_stats['area_features']")
    assert int(n_add) == 4 and int(rom_latency) == 0 and not t2b, "fitted on n_add 4 / ROM 0 / parallel only"
    F = final_fit()["kan"]
    lut = F["osat_factor"] * hybrid_eval(F, area_features)
    L = len(layers) - 1
    oob = []
    if max_fan_in is not None:
        assert len(max_fan_in) == L, (max_fan_in, layers)
        cyc = kan_cycles([int(m) for m in max_fan_in], n_add, rom_latency, t2b)
    else:
        cyc = kan_cycles([int(layers[l]) for l in range(L)], n_add, rom_latency, t2b)
        oob.append("kan:cycles from dense fan-in")
    return {"LUTs": lut, "clk_ns": 0.0, "latency_cycles": cyc, "n0": None, "n1": None, "n_add": n_add,
            "lut_model": "final_hybrid_v12f", "type": "kan_final", "oob": oob,
            "info": {"kan_romc": area_features["ROMC"], "kan_trans": area_features["TRANS"],
                     "kan_edges": area_features["E"]}}


def mf_folded_final(flen, nf, s_m, s_n, in_bits, rmf_mul, fold_entries=None):
    """Folded matched filter LUT estimation using DSP multipliers."""
    assert int(s_n) == 0, "s_n must be 0"
    if fold_entries is None:
        raise ValueError("final MF predictor needs the exact fold")
    insts = [e for e in fold_entries if e is not None]
    assert len(insts) == int(rmf_mul), "fold must carry an RMF entry iff use_rmf"
    F = final_fit()["mf"]
    n_used = max(1, int(flen) // int(nf)) * int(nf)
    lut = 0.0
    for e in insts:
        assert len(e) == 6, f"invalid fold entry {e}"
        W, S2, _tier, acc_w, mromc, mtrans = e
        lut += hybrid_eval(F, mf_final_features(n_used, nf, s_m, in_bits, W, S2, acc_w, mromc, mtrans))
    return {"lut_ext": lut, "dsp_ext": 2.0 * len(insts), "clk_ns": 0.0, "oob": []}


def argmax_final(n_classes, out_bits, opt, kan_lut):
    """Argmax depth and timing evaluation."""
    F = final_fit()
    t, A = F["timing"], F["argmax"]
    lk = math.log2(max(2.0, float(kan_lut)))
    oob = [] if int(out_bits) == 6 else [f"argmax:out_bits={out_bits}; fitted at 6"]
    if int(n_classes) <= 2:
        if not opt.get("comb_argmax"):
            raise ValueError("final predictors price the 2-class combinational argmax only")
        per = t["c0"] + t["c_c2"] + t["c_lkan"] * lk
        return {"latency_cycles": 0, "LUTs": A["comb2"]["lut"], "clk_ns": per, "levels_per_stage": 0,
                "meets": final_meets_timing(per), "option": "comb2", "oob": oob}
    if int(n_classes) != 32:
        oob.append(f"argmax:{n_classes} classes priced off the 32-class rows")
    lv = argmax_levels(n_classes)
    rows = [("l0", 0), ("l5", 5), ("l3", 3)]
    if not opt.get("comb_argmax"):
        rows = rows[1:]
    cand = []
    for name, lvl in rows:
        per = t["c0"] + (t["c_l0"] if name == "l0" else 0.0) + (t["c_l5"] if name == "l5" else 0.0) + t["c_lkan"] * lk
        cand.append((0 if lvl == 0 else -(-lv // lvl), name, lvl, per))
    cand.sort()
    pick = next((c for c in cand if final_meets_timing(c[3])), None)
    if pick is None:
        pick = min(cand, key=lambda c: c[3])
        oob.append(f"argmax:no option is predicted to meet {QICK_PERIOD_NS} ns")
    cyc, name, lvl, per = pick
    return {"latency_cycles": cyc, "LUTs": A[name]["lut"], "clk_ns": per, "levels_per_stage": lvl,
            "meets": final_meets_timing(per), "option": name, "oob": oob}


def buildable_options(result):
    """Implementation options priced by the cost function."""
    yield {"n_add": 4, "rom_latency": 0, "comb_argmax": True}


def latency_target_ns(n_qubits):
    """Latency normalizer T* of the objective: $QK_LATENCY_TARGET_NS if set, else 24 ns for one qubit
    and 32 ns for several."""
    v = os.environ.get("QK_LATENCY_TARGET_NS", "")
    if v.strip():
        return float(v)
    return 24.0 if int(n_qubits) == 1 else 32.0


def measured_predictors():
    """The Vivado-measured predictor set (folded realization only)."""
    return {"kan": predict_kan_final, "mf_folded": mf_folded_final,
            "int_folded": _int_excised, "encoder": None, "encoder_dsps": False,
            "folded_enc_type": "folded_measured", "options": buildable_options,
            "argmax": argmax_final, "fold_exact": True, "final_area": True,
            "cycles_objective": True, "meets_timing": final_meets_timing}
