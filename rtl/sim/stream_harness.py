"""Pyverilator driver for streaming preprocessor simulation."""

import os
import shutil

import numpy as np
import pyverilator

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from golden import pack_iq  # noqa: E402


_BUILT_TOPS = set()


def build(work_dir, sources, top_v, mem_files=()):
    """Concatenate SV sources (paths) into work_dir/top_v (pyverilator needs
    a .v extension), copy the $readmemb files next to it, chdir there (the
    .mem paths resolve against the cwd at sim time) and verilate. Each call
    must get its own work_dir: obj_dir is never shared across designs.

    HAZARD: two models with the same top name loaded into ONE process
    silently alias (the second V<top> library runs the first one's code -
    wrong outputs, no error). Hence one top name per process."""
    top = os.path.splitext(os.path.basename(top_v))[0]
    assert top not in _BUILT_TOPS, \
        f"top '{top}' already verilated in this process (models would alias)"
    _BUILT_TOPS.add(top)
    os.makedirs(work_dir, exist_ok=True)
    with open(os.path.join(work_dir, top_v), "w") as f:
        for p in sources:
            f.write(open(p).read() + "\n")
    for m in mem_files:
        shutil.copy(m, os.path.join(work_dir, os.path.basename(m)))
    os.chdir(work_dir)
    return pyverilator.PyVerilator.build(top_v)


def has_port(sim, name):
    try:
        getattr(sim.io, name)
        return True
    except Exception:
        return False


def reset(sim, ticks=2):
    """Assert reset for `ticks` cycles and release. No idle cycles after
    the release: the first sample may arrive on the very next edge (the
    advance-address read has already loaded w[0] during reset)."""
    sim.io.reset_n = 0
    sim.io.s_axis_tvalid = 0
    sim.io.s_axis_tdata = 0
    if has_port(sim, "m_axis_tready"):
        sim.io.m_axis_tready = 1
    for _ in range(ticks):
        sim.clock.tick()
    sim.io.reset_n = 1


def run_stream(sim, shots, *, valid="m_axis_tvalid", captures=(("m_axis_tdata", 0),),
               gap_prob=0.0, rng=None, tail=8):
    """Stream `shots` (n, S, 2) int array and return, per capture spec
    (port, delay), a list with one value per shot: `port` read `delay`
    ticks after the tick on which `valid` was observed high.

    Asserts s_axis_tready stays high (m_axis_tready is tied 1)."""
    rng = rng or np.random.default_rng(0)
    shots = np.asarray(shots)
    n, S = shots.shape[0], shots.shape[1]
    out = {c: [] for c in captures}
    pending = []          # (ticks_remaining, capture spec)
    max_delay = max(d for _, d in captures)

    def after_tick():
        nonlocal pending
        still = []
        for rem, c in pending:
            if rem == 0:
                out[c].append(int(getattr(sim.io, c[0])))
            else:
                still.append((rem - 1, c))
        pending = still
        if int(getattr(sim.io, valid)):
            for c in captures:
                if c[1] == 0:
                    out[c].append(int(getattr(sim.io, c[0])))
                else:
                    pending.append((c[1] - 1, c))

    for s in range(n):
        k = 0
        while k < S:
            if gap_prob > 0 and rng.random() < gap_prob:
                sim.io.s_axis_tvalid = 0
                sim.io.s_axis_tdata = int(rng.integers(0, 1 << 32))
            else:
                sim.io.s_axis_tdata = pack_iq(shots[s, k, 0], shots[s, k, 1])
                sim.io.s_axis_tvalid = 1
                assert int(sim.io.s_axis_tready) == 1, "tready deasserted mid-stream"
                k += 1
            sim.clock.tick()
            after_tick()
    sim.io.s_axis_tvalid = 0
    for _ in range(tail + max_delay):
        sim.clock.tick()
        after_tick()
    for c in captures:
        assert len(out[c]) == n, f"{c}: captured {len(out[c])} words for {n} shots"
    return out
