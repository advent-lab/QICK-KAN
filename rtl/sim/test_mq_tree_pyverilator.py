#!/usr/bin/env python3
"""Pyverilator simulation suite for emitted multi-qubit readout trees."""

import os
import sys
import json
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import stream_harness as H          # noqa: E402
from golden import pack_iq          # noqa: E402

tree = os.path.realpath(sys.argv[1])
gap_prob = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
man = json.load(open(os.path.join(tree, "manifest.json")))
g = np.load(os.path.join(tree, "sim", "golden_vectors.npz"))
raw, codes = g["raw"].astype(np.int64), g["codes_folded"].astype(np.int64)   # raw (n, nq, flen, 2)
layout = [int(q) for q in man["layout"]]
b = man["kan_layers_bitwidth"][0]
C, out_bw = man["kan_layers"][-1], man["kan_layers_bitwidth"][-1]
F = codes.shape[1]
n_sim, flen = raw.shape[0], raw.shape[2]
kan_lat = man["kan_latency_cycles"]
dec = man["decision_latency_cycles"]["mq_folded"]
work = tempfile.mkdtemp(prefix="mq_tree_")
fails = []


def check(name, ok, detail):
    print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}", flush=True)
    if not ok:
        fails.append(name)


def mems_of(module):
    p = os.path.join(tree, "preproc", f"{module}_weights.mem")
    return [p] if os.path.exists(p) else []


# ---- 1. each preprocessor alone ----
for grp in man["groups"]:
    mod, k = grp["module"], layout.index(grp["q"])
    sim = H.build(os.path.join(work, mod), [os.path.join(tree, "preproc", f"{mod}.sv")], f"{mod}.v", mems_of(mod))
    exp = codes[:, grp["f0"]:grp["f1"]]
    for regime, gp in (("gapless", 0.0), ("gapped", gap_prob)):
        H.reset(sim)
        out = H.run_stream(sim, raw[:, k], gap_prob=gp, rng=np.random.default_rng(7))
        words = out[("m_axis_tdata", 0)]
        got = np.array([[(w >> (i * b)) & ((1 << b) - 1) for i in range(exp.shape[1])] for w in words])
        bad = int((got != exp).any(axis=1).sum())
        check(f"{mod} [{regime}]", bad == 0,
              f"{len(words)}/{n_sim} shots, {exp.shape[1]} codes each, {bad} bad shots "
              f"(tail {grp['tail']}, {grp['kind']}, N_F {grp['nf']})")


# ---- 2. the emitted top with a KAN stub ----
def stub_kan():
    return f"""// TEST STUB (not shipped): fixed-latency stand-in for the VHDL KAN core.
module kan_flat (input logic clk, input logic en, input logic [{F*b-1}:0] codes_flat,
                 output logic [{C*out_bw-1}:0] out_flat);
    logic [{C*out_bw-1}:0] f, pipe [0:{kan_lat-1}];
    always_comb for (int c = 0; c < {C}; c++)
        f[c*{out_bw} +: {out_bw}] = {out_bw}'({out_bw + 2}'(codes_flat[((3*c) % {F})*{b} +: {b}])
                                  - {out_bw + 2}'(codes_flat[((5*c + 1) % {F})*{b} +: {b}]));
    always_ff @(posedge clk) begin
        pipe[0] <= f;
        for (int i = 1; i < {kan_lat}; i++) pipe[i] <= pipe[i-1];
    end
    assign out_flat = pipe[{kan_lat-1}];
endmodule
"""


def stub_ref(cd):
    v = np.stack([cd[:, (3 * c) % F] - cd[:, (5 * c + 1) % F] for c in range(C)], axis=1)
    v = ((v + (1 << (out_bw - 1))) % (1 << out_bw)) - (1 << (out_bw - 1))     # out_bw-bit wrap
    return np.argmax(v, axis=1)


assert kan_lat >= 1
srcs = [os.path.join(tree, "preproc", f"{grp['module']}.sv") for grp in man["groups"]]
srcs += [os.path.join(tree, "top", f"{man['argmax']['module']}.sv"), os.path.join(tree, "top", "top_readout_mq.sv")]
sp = os.path.join(work, "kan_stub.sv")
open(sp, "w").write(stub_kan())
mems = sum((mems_of(grp["module"]) for grp in man["groups"]), [])
sim = H.build(os.path.join(work, "top"), srcs + [sp], "top_readout_mq.v", mems)
ref = stub_ref(codes)
used = {}
for grp in man["groups"]:
    used[grp["q"]] = max(used.get(grp["q"], 0), grp["n_used"])

for regime in ("aligned", "gapped", "skewed"):
    rng = np.random.default_rng({"aligned": 1, "gapped": 2, "skewed": 3}[regime])
    sim.io.reset_n = 0
    for q in layout:
        setattr(sim.io, f"s_axis_tvalid_{q}", 0); setattr(sim.io, f"s_axis_tdata_{q}", 0)
    sim.clock.tick(); sim.clock.tick()
    sim.io.reset_n = 1
    tick, seen, last_ticks = 0, [], []
    for sh in range(n_sim):
        kk = {q: 0 for q in layout}
        delay = {q: (int(rng.integers(0, 6)) if regime == "skewed" else 0) for q in layout}
        used_tick = {}
        while any(kk[q] < flen for q in layout):
            common_gap = regime == "gapped" and rng.random() < gap_prob
            for q in layout:
                idle = kk[q] >= flen or delay[q] > 0 or common_gap or (regime == "skewed" and rng.random() < gap_prob)
                if delay[q] > 0:
                    delay[q] -= 1
                if idle:
                    setattr(sim.io, f"s_axis_tvalid_{q}", 0)
                    setattr(sim.io, f"s_axis_tdata_{q}", int(rng.integers(0, 1 << 32)))
                else:
                    k = layout.index(q)
                    setattr(sim.io, f"s_axis_tdata_{q}", pack_iq(raw[sh, k, kk[q], 0], raw[sh, k, kk[q], 1]))
                    setattr(sim.io, f"s_axis_tvalid_{q}", 1)
                    kk[q] += 1
                    if kk[q] == used[q]:
                        used_tick[q] = tick
            sim.clock.tick()
            if int(sim.io.state_valid):
                seen.append((tick, int(sim.io.state)))
            tick += 1
        last_ticks.append(max(used_tick.values()))
    for q in layout:
        setattr(sim.io, f"s_axis_tvalid_{q}", 0)
    for _ in range(dec + 8):
        sim.clock.tick()
        if int(sim.io.state_valid):
            seen.append((tick, int(sim.io.state)))
        tick += 1
    got = [v for _, v in seen]
    lats = sorted({t - lt + 1 for (t, _), lt in zip(seen, last_ticks)})
    bad = sum(int(a != b_) for a, b_ in zip(got, ref))
    check(f"top_readout_mq [{regime}]", len(seen) == n_sim and bad == 0 and lats == [dec],
          f"{len(seen)}/{n_sim} decisions, {bad} mismatches vs golden, decision latency {lats} (manifest {dec})")

# ---- 3. the AXI super-packet wrapper (gated: whole traces in), if the tree has one ----
# One 32*NQ-bit word per sample tick (word k = qubit layout[k], single-qubit
# I/Q format), one tvalid -> the streams are aligned by construction, so the
# aligned regime is the wrapper's whole contract. Same KAN stub, same goldens;
# decisions and decision latency must match the inner top's.
wrap_sv = os.path.join(tree, "top", "top_readout_mq_axi.sv")
gated = os.path.exists(wrap_sv) and "shot_start" in open(wrap_sv).read()


def junk_word(rng):
    return sum(int(rng.integers(0, 1 << 32)) << (32 * k) for k in range(len(layout)))


def window_word(sh, k_s):
    word = 0
    for k, q in enumerate(layout):
        word |= int(pack_iq(raw[sh, k, k_s, 0], raw[sh, k, k_s, 1])) << (32 * k)
    return word


def run_gated(simg, regime, shift=0):
    """Whole traces into the gated wrapper. Window samples =
    the golden shot at positions [ws + shift, ws + shift + flen) of the trace;
    every other beat is random junk (it must never reach a preprocessor).
      count:   TRACE_LEN-beat traces back to back, random tvalid gaps, no
               shot_start (the default TRACE_LEN parameter);
      trigger: a continuous stream (TRACE_LEN = 0 shim): random junk between
               shots, shot_start marks sample 0, either on that beat or on an
               idle cycle just before it (the pending path); after the window,
               junk until the next marker.
    Returns (decisions, latencies from the last window beat)."""
    rng = np.random.default_rng({"count": 11, "trigger": 12}[regime] + 100 * shift)
    simg.io.reset_n = 0
    simg.io.s_axis_tvalid = 0
    simg.io.s_axis_tdata = 0
    simg.io.shot_start = 0
    simg.clock.tick(); simg.clock.tick()
    simg.io.reset_n = 1
    st = {"tick": 0, "seen": []}

    def cycle(valid, word, ss=0):
        simg.io.s_axis_tvalid = int(valid)
        simg.io.s_axis_tdata = word
        simg.io.shot_start = int(ss)
        simg.clock.tick()
        if int(simg.io.state_valid):
            st["seen"].append((st["tick"], int(simg.io.state)))
        st["tick"] += 1

    last_ticks = []
    for sh in range(n_sim):
        if regime == "trigger":
            for _ in range(int(rng.integers(0, 300))):            # continuous junk between shots
                cycle(rng.random() > 0.2, junk_word(rng))
            early = rng.random() < 0.5                             # marker on an idle cycle before sample 0
            if early:
                cycle(0, junk_word(rng), ss=1)
            n_beats = ws + flen + int(rng.integers(0, 200))
        else:
            early, n_beats = False, tl
        b = 0
        while b < n_beats:
            if rng.random() < gap_prob * 0.5:
                cycle(0, junk_word(rng))
                continue
            in_win = ws + shift <= b < ws + shift + flen
            word = window_word(sh, b - ws - shift) if in_win else junk_word(rng)
            if in_win and b - ws - shift == max_used - 1:
                last_ticks.append(st["tick"])
            cycle(1, word, ss=int(regime == "trigger" and b == 0 and not early))
            b += 1
    for _ in range(dec + 8):
        cycle(0, 0)
    got = [v for _, v in st["seen"]]
    lats = sorted({t - lt + 1 for (t, _), lt in zip(st["seen"], last_ticks)})
    return got, lats


if gated:
    wg = man.get("window_gate") or {}
    ws, tl = int(man["preproc"]["sig_start"]), int(wg.get("trace_len", 0))
    assert wg.get("start", ws) == ws and wg.get("length", flen) == flen, "manifest window_gate != preproc window"
    assert tl >= ws + flen, f"trace_len {tl} < window end {ws + flen}"
    max_used = max(used.values())
    shim = os.path.join(work, "wrap_trig.sv")
    nqw = 32 * len(layout)
    IW = max(1, (int(C) - 1).bit_length())
    open(shim, "w").write(
        f"module wrap_trig (input logic clk, input logic reset_n, input logic [{nqw - 1}:0] s_axis_tdata,\n"
        f"    input logic s_axis_tvalid, output logic s_axis_tready, input logic shot_start,\n"
        f"    output logic [{IW - 1}:0] state, output logic state_valid, output logic [{C * out_bw - 1}:0] kan_out_flat);\n"
        f"    top_readout_mq_axi #(.TRACE_LEN(0)) u (.*);\nendmodule\n")
    simg = H.build(os.path.join(work, "wrap_gated"), srcs + [sp, wrap_sv], "top_readout_mq_axi.v", mems)
    simt = H.build(os.path.join(work, "wrap_trig"), srcs + [sp, wrap_sv, shim], "wrap_trig.v", mems)
    for regime, simx in (("count", simg), ("trigger", simt)):
        got, lats = run_gated(simx, regime)
        bad = sum(int(a != b_) for a, b_ in zip(got, ref))
        what = (f"TRACE_LEN {tl} back to back" if regime == "count" else "TRACE_LEN 0, shot_start framing, continuous junk")
        check(f"top_readout_mq_axi [gated, {regime}]", len(got) == n_sim and bad == 0 and lats == [dec],
              f"{what}: window [{ws}, {ws + flen}) of each trace, {len(got)}/{n_sim} decisions, {bad} mismatches "
              f"vs golden, decision latency from the last window sample {lats} (manifest {dec})")
    got, _ = run_gated(simg, "count", shift=1)                     # negative control: window misplaced by 1
    bad = sum(int(a != b_) for a, b_ in zip(got, ref))
    check("top_readout_mq_axi [gated, negative control: window +1]", bad > 0 or len(got) != n_sim,
          f"{bad} mismatches (must be > 0)")

# ---- 4. the gated per-qubit-streams top, if the tree has one ----
streams_sv = os.path.join(tree, "top", "top_readout_mq_gated.sv")


def run_gated_streams(sims, regime, shift=0):
    """Whole traces into the gated per-qubit-streams top (one gate per stream).
    Every stream gets its own start delay (0-5 idle cycles: skew) and random
    gaps; its window samples sit at [ws + shift, ws + shift + flen) of its own
    trace, junk elsewhere.
      count:   TRACE_LEN beats per stream per shot, no shot_start; streams
               re-synchronize per shot (none runs a whole shot ahead);
      trigger: TRACE_LEN 0 shim; continuous junk on every stream between
               shots; ONE shared shot_start, on an idle cycle or on the shot's
               first cycle; each stream's next beat is its own sample 0, and its
               trace continues with junk after the window."""
    rng = np.random.default_rng({"count": 31, "trigger": 32}[regime] + 100 * shift)
    sims.io.reset_n = 0
    for q in layout:
        setattr(sims.io, f"s_axis_tvalid_{q}", 0); setattr(sims.io, f"s_axis_tdata_{q}", 0)
    sims.io.shot_start = 0
    sims.clock.tick(); sims.clock.tick()
    sims.io.reset_n = 1
    st = {"tick": 0, "seen": []}

    def cycle(valid, word, ss=0):
        for q in layout:
            setattr(sims.io, f"s_axis_tvalid_{q}", int(valid[q]))
            setattr(sims.io, f"s_axis_tdata_{q}", int(word[q]))
        sims.io.shot_start = int(ss)
        sims.clock.tick()
        if int(sims.io.state_valid):
            st["seen"].append((st["tick"], int(sims.io.state)))
        st["tick"] += 1

    def j32():
        return int(rng.integers(0, 1 << 32))

    last_ticks = []
    for sh in range(n_sim):
        early = False
        if regime == "trigger":
            for _ in range(int(rng.integers(0, 300))):              # continuous junk between shots
                cycle({q: rng.random() > 0.2 for q in layout}, {q: j32() for q in layout})
            early = rng.random() < 0.5                              # shared marker on an idle cycle first
            if early:
                cycle({q: 0 for q in layout}, {q: j32() for q in layout}, ss=1)
            n_b = {q: ws + flen + int(rng.integers(0, 200)) for q in layout}
        else:
            n_b = {q: tl for q in layout}
        delay = {q: int(rng.integers(0, 6)) for q in layout}
        b = {q: 0 for q in layout}
        used_tick, first = {}, True
        while any(b[q] < n_b[q] for q in layout):
            valid, word = {}, {}
            for q in layout:
                idle = b[q] >= n_b[q] or delay[q] > 0 or rng.random() < gap_prob * 0.5
                if delay[q] > 0:
                    delay[q] -= 1
                if idle:
                    valid[q], word[q] = 0, j32()
                    continue
                k, pos = layout.index(q), b[q] - ws - shift
                in_win = 0 <= pos < flen
                word[q] = int(pack_iq(raw[sh, k, pos, 0], raw[sh, k, pos, 1])) if in_win else j32()
                if in_win and pos == used[q] - 1:
                    used_tick[q] = st["tick"]
                valid[q] = 1
                b[q] += 1
            cycle(valid, word, ss=int(regime == "trigger" and first and not early))
            first = False
        last_ticks.append(max(used_tick.values()) if used_tick else -1)
    for _ in range(dec + 8):
        cycle({q: 0 for q in layout}, {q: 0 for q in layout})
    got = [v for _, v in st["seen"]]
    lats = sorted({t - lt + 1 for (t, _), lt in zip(st["seen"], last_ticks)})
    return got, lats


if os.path.exists(streams_sv):
    wg = man.get("window_gate") or {}
    ws, tl = int(man["preproc"]["sig_start"]), int(wg.get("trace_len", 0))
    assert tl >= ws + flen, f"trace_len {tl} < window end {ws + flen}"
    IW = max(1, (int(C) - 1).bit_length())
    pdecl = "".join(f"    input logic [31:0] s_axis_tdata_{q}, input logic s_axis_tvalid_{q}, output logic s_axis_tready_{q},\n"
                    for q in sorted(layout))
    shim_s = os.path.join(work, "streams_trig.sv")
    open(shim_s, "w").write(
        f"module streams_trig (input logic clk, input logic reset_n,\n{pdecl}    input logic shot_start,\n"
        f"    output logic [{IW - 1}:0] state, output logic state_valid, output logic [{C * out_bw - 1}:0] kan_out_flat);\n"
        f"    top_readout_mq_gated #(.TRACE_LEN(0)) u (.*);\nendmodule\n")
    sims = H.build(os.path.join(work, "streams_gated"), srcs + [sp, streams_sv], "top_readout_mq_gated.v", mems)
    simst = H.build(os.path.join(work, "streams_trig"), srcs + [sp, streams_sv, shim_s], "streams_trig.v", mems)
    for regime, simx in (("count", sims), ("trigger", simst)):
        got, lats = run_gated_streams(simx, regime)
        bad = sum(int(a != b_) for a, b_ in zip(got, ref))
        what = (f"TRACE_LEN {tl} per stream" if regime == "count" else "TRACE_LEN 0, shared shot_start, continuous junk")
        check(f"top_readout_mq_gated [{regime}, skewed streams]", len(got) == n_sim and bad == 0 and lats == [dec],
              f"{what}, per-stream skew 0-5 + gaps: window [{ws}, {ws + flen}), {len(got)}/{n_sim} decisions, {bad} "
              f"mismatches vs golden, decision latency from the last stream's last window sample {lats} (manifest {dec})")
    got, _ = run_gated_streams(sims, "count", shift=1)             # negative control: window misplaced by 1
    bad = sum(int(a != b_) for a, b_ in zip(got, ref))
    check("top_readout_mq_gated [negative control: window +1]", bad > 0 or len(got) != n_sim,
          f"{bad} mismatches (must be > 0)")

if os.path.exists(wrap_sv) and not gated:
    simw = H.build(os.path.join(work, "wrap"), srcs + [sp, wrap_sv], "top_readout_mq_axi.v", mems)
    simw.io.reset_n = 0
    simw.io.s_axis_tvalid = 0
    simw.io.s_axis_tdata = 0
    simw.clock.tick(); simw.clock.tick()
    simw.io.reset_n = 1
    tick, seen, last_ticks = 0, [], []
    max_used = max(used.values())
    for sh in range(n_sim):
        for k_s in range(flen):
            word = 0
            for k, q in enumerate(layout):
                word |= int(pack_iq(raw[sh, k, k_s, 0], raw[sh, k, k_s, 1])) << (32 * k)
            simw.io.s_axis_tdata = word
            simw.io.s_axis_tvalid = 1
            if k_s + 1 == max_used:
                last_ticks.append(tick)
            simw.clock.tick()
            if int(simw.io.state_valid):
                seen.append((tick, int(simw.io.state)))
            tick += 1
    simw.io.s_axis_tvalid = 0
    for _ in range(dec + 8):
        simw.clock.tick()
        if int(simw.io.state_valid):
            seen.append((tick, int(simw.io.state)))
        tick += 1
    got = [v for _, v in seen]
    bad = sum(int(a != b_) for a, b_ in zip(got, ref))
    lats = sorted({t - lt + 1 for (t, _), lt in zip(seen, last_ticks)})
    check("top_readout_mq_axi [super-packet]", len(seen) == n_sim and bad == 0 and lats == [dec],
          f"{len(seen)}/{n_sim} decisions, {bad} mismatches vs golden, decision latency {lats} (manifest {dec})")

print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
