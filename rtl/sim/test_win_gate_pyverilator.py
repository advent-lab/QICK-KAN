#!/usr/bin/env python3
"""Pyverilator unit test for acquisition-window gate logic."""
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import stream_harness as H          # noqa: E402
import templates as T               # noqa: E402

# (win_start, win_len, trace_len): typical windows (Fermilab traces 770, Lienhard 1000) + edge cases
CONFIGS = [(50, 450, 770), (0, 500, 1000), (0, 100, 1000), (50, 50, 770), (0, 300, 0), (50, 250, 0),
           (3, 5, 8), (0, 4, 4), (2, 3, 0)]
CYCLES = 30000
work = tempfile.mkdtemp(prefix="win_gate_")
fails = []


def check(name, ok, detail):
    print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}", flush=True)
    if not ok:
        fails.append(name)


def stimulus(rng, ws, wl, tl, markers):
    """beat / shot_start per cycle. Markers are >= the window end apart (the
    gate's documented requirement), placed both on beat cycles and on idle
    cycles; with tl > 0 and markers, they land at random points (resync)."""
    end = ws + wl
    beat = (rng.random(CYCLES) < 0.75).astype(int)
    ss = np.zeros(CYCLES, dtype=int)
    if markers:
        t, since = int(rng.integers(0, 40)), 0
        while t < CYCLES:
            ss[t] = 1
            gap = end + int(rng.integers(0, max(2, end)))      # beats until the next marker
            n = 0
            while t < CYCLES and n < gap:
                t += 1
                n += int(t < CYCLES and beat[t])
    return beat, ss


def spec(beat, ss, ws, wl, tl):
    end, out = ws + wl, np.zeros(len(beat), dtype=int)
    k, pending = (0 if tl > 0 else end), False                  # k = beats since the shot start;
    #                                       trigger-only: no shot until the first marker
    for t in range(len(beat)):
        if ss[t]:
            pending = True
        if beat[t]:
            if pending:
                k, pending = 0, False
            idx = k % tl if tl > 0 else k
            out[t] = int(ws <= idx < end)
            k += 1
    return out


for i, (ws, wl, tl) in enumerate(CONFIGS):
    gate = T.emit_window_gate_sv(ws, wl, module=f"win_gate_{i}")
    shim = (f"module tb_gate_{i} (input logic clk, input logic reset_n, input logic beat, "
            f"input logic shot_start, output logic pass);\n"
            f"    win_gate_{i} #(.TRACE_LEN({tl})) u (.clk(clk), .reset_n(reset_n), .beat(beat), "
            f".shot_start(shot_start), .pass(pass));\nendmodule\n")
    d = os.path.join(work, f"g{i}")
    os.makedirs(d)
    open(os.path.join(d, "gate.sv"), "w").write(gate)
    open(os.path.join(d, "shim.sv"), "w").write(shim)
    sim = H.build(os.path.join(d, "build"), [os.path.join(d, "shim.sv"), os.path.join(d, "gate.sv")],
                  f"tb_gate_{i}.v")
    for markers in ([False, True] if tl > 0 else [True]):
        rng = np.random.default_rng(100 * i + int(markers))
        beat, ss = stimulus(rng, ws, wl, tl, markers)
        sim.io.reset_n = 0
        sim.io.beat = 0
        sim.io.shot_start = 0
        sim.clock.tick(); sim.clock.tick()
        sim.io.reset_n = 1
        got = np.zeros(CYCLES, dtype=int)
        for t in range(CYCLES):
            sim.io.beat = int(beat[t])
            sim.io.shot_start = int(ss[t])
            got[t] = int(sim.io.pass_) if hasattr(sim.io, "pass_") else int(getattr(sim.io, "pass"))
            sim.clock.tick()
        exp = spec(beat, ss, ws, wl, tl)
        neg = spec(beat, ss, ws + 1, wl, tl)
        n_bad = int((got != exp).sum())
        mode = ("TRACE_LEN " + str(tl) if tl > 0 else "trigger only") + (" + shot_start" if markers and tl > 0 else "")
        must_drop = tl == 0 or ws > 0 or ws + wl < tl          # a window = whole trace drops nothing
        check(f"win_gate [{ws},{ws + wl}) {mode}", n_bad == 0 and exp.sum() > 0
              and ((beat & (1 - exp)).sum() > 0 or not must_drop)
              and int((got != neg).sum()) > 0,
              f"{CYCLES} cycles, {int(beat.sum())} beats, {int(exp.sum())} passed, {int(ss.sum())} markers, "
              f"{n_bad} mismatches vs spec; negative control (window +1) {int((got != neg).sum())} mismatches")

print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
