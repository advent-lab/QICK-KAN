#!/usr/bin/env python3
"""
build_bundle.py - a self-contained Vivado out-of-context (OOC) synthesis +
implementation bundle for one or more trees emitted by rtl/emit_mq_design.py.

With --sim, each tree is first simulated on exactly the files that are packed
(GHDL on the KAN core, then the L2 stream ladder in the chain packer); without
it, the trees are packed as emitted (rtl/emit_mq_design.py has already checked
them bit-exactly against the trained model).
Then each tree's gated super-packet top (window gate + all matched filters +
KAN + argmax, one netlist, keep_hierarchy on every matched-filter instance, MF
multiplies on DSPs, framing inputs timed) is packed as one OOC run at the given
clock constraint and FPGA part, with the predictions written BEFORE any
implementation result exists. Predicted LUTs = the cost model's chain
prediction (the tree's prediction.json, written by the emitter) + a fixed GATE_LUT for the window gate (measured 19-24 LUT + 12 FF
on the final designs; the gate does not scale with the design).

Bundle layout (OUT/):
  <SWEEP>/<run_id>/synth_ooc.tcl + design files + mem_src/   one run per tree
  <SWEEP>/configs.csv, runlist.csv, verify_report.json
  PREDICTIONS.csv, BUNDLE_MANIFEST.json, RUNME.md
  run_campaign.py, collect_sweep_results.py                   to run / collect
OUT.tar.gz (+ .sha256) unless --no_tar. Packer (and --sim) logs go to OUT_work/ (not shipped).

On the Vivado machine:
  python3 run_campaign.py --root . --jobs 4
  python3 collect_sweep_results.py <SWEEP> --out results.csv

usage:
  python vivado/build_bundle.py TREE [TREE ...] --out DIR [--names N1 N2 ...]
      [--clock 3.0] [--part xczu49dr-ffvf1760-2-e] [--sweep CHAINS]
      [--hdl_python PY] [--ghdl GHDL] [--no_tar] [--sim]
--hdl_python: a python with pyverilator (verilator on PATH), needed by the
packer; --ghdl: the GHDL binary (default `ghdl` on PATH), used with --sim.
"""
import os
import re
import csv
import sys
import glob
import json
import shutil
import hashlib
import tarfile
import argparse
import subprocess
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

PART = os.environ.get("QK_PART") or "xczu49dr-ffvf1760-2-e"   # $QK_PART overrides
GATE_LUT = 21          # window gate, fixed additive (mean of the measured gate rows)


def _run(cmd, log, env=None, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)
    open(log, "w").write(r.stdout + r.stderr)
    return r.returncode, r.stdout + r.stderr


def runlist_from_configs(sweep_dir):
    """One run per configs.csv row, so runner and collector agree on run_ids
    and report locations."""
    rows = []
    for r in csv.DictReader(open(os.path.join(sweep_dir, "configs.csv"))):
        rd = r.get("report_dir") or r["run_id"]
        launch, tcl = r.get("launch_dir") or rd, r.get("tcl") or "synth_ooc.tcl"
        if not os.path.isfile(os.path.join(sweep_dir, launch, tcl)):
            print(f"[warn] {os.path.basename(sweep_dir)}/{r['run_id']}: no {launch}/{tcl} - skipped")
            continue
        rows.append(dict(run_id=r["run_id"], launch_dir=launch, tcl=tcl, report_dir=rd))
    return rows


def pack_tree(tree, run_id, work_dir, clock, part, hdl_python, ghdl, sim=False):
    """Pack one tree as an OOC run (with sim: simulate it first); returns (launch dir, config row, prediction)."""
    d = os.path.join(work_dir, run_id)
    os.makedirs(d, exist_ok=True)
    if sim:
        rc, out = _run(["bash", os.path.join(REPO, "rtl", "sim", "run_ghdl_kan.sh"), tree],
                       os.path.join(d, "ghdl.log"), env=dict(os.environ, GHDL=ghdl))
        assert rc == 0 and "PASS: GHDL KAN core simulation matches golden vectors" in out, f"{run_id}: GHDL (see {d})"
    chains = os.path.join(work_dir, "chains")
    rc, out = _run([hdl_python, os.path.join(REPO, "rtl", "pack_mq_chain_handoff.py"), tree, "--sweep", run_id,
                    "--out_dir", chains, "--clocks", str(clock), "--part", part] + ([] if sim else ["--skip_ladder"]),
                   os.path.join(d, "pack.log"))
    assert rc == 0, f"{run_id}: chain packer failed (see {d}/pack.log)"
    (row,) = list(csv.DictReader(open(os.path.join(chains, run_id, "configs.csv"))))
    p = json.load(open(os.path.join(tree, "prediction.json")))
    return os.path.join(chains, run_id, row["launch_dir"]), row, p


def build(trees, out, names=None, sweep="CHAINS", clock=3.0, part=PART, hdl_python=None,
          ghdl="ghdl", make_tar=True, sim=False):
    """Pack (with sim: simulate first) and bundle the given emitted trees; returns the bundle dir."""
    hdl_python = hdl_python or sys.executable
    trees = [os.path.realpath(t) for t in trees]
    names = names or [f"d{i:02d}_" + re.sub(r"[^A-Za-z0-9_]+", "_", os.path.basename(os.path.dirname(t)))
                      for i, t in enumerate(trees)]
    assert len(names) == len(trees) and len(set(names)) == len(names), "need one unique name per tree"
    out = os.path.abspath(out)
    gate_dir = out + "_work"
    for p_ in (out, gate_dir):
        if os.path.exists(p_):
            shutil.rmtree(p_)
    sw = os.path.join(out, sweep)
    os.makedirs(sw)
    os.makedirs(gate_dir)
    clk_s = f"{float(clock)}"
    rows, preds, skipped = [], [], []
    for tree, run_id in zip(trees, names):
        try:
            launch, row, p = pack_tree(tree, run_id, gate_dir, clock, part, hdl_python, ghdl, sim)
        except (AssertionError, FileNotFoundError, ValueError) as e:
            skipped.append((tree, str(e)))
            print(f"[bundle] SKIPPED {tree}: {e}", flush=True)
            continue
        dst = os.path.join(sw, run_id)
        shutil.copytree(launch, dst)
        m = json.load(open(os.path.join(tree, "manifest.json")))
        wg = m["window_gate"]
        win = f"[{wg['start']}, {wg['start'] + wg['length']}) of {wg['trace_len']}"
        pps = glob.glob(os.path.join(dst, "pp_*.sv"))
        rows.append(dict(row, run_id=run_id, sweep=sweep, checkpoint=m["checkpoint"], window=win,
                         layout="-".join(str(q) for q in m["layout"]), launch_dir=run_id, report_dir=run_id))
        preds.append(dict(sweep=sweep, run_id=run_id, checkpoint=m["checkpoint"], window=win, n_mf_instances=len(pps),
                          pred_lut=round(p["pred_total_lut"] + GATE_LUT, 1),
                          pred_chain_lut=round(p["pred_total_lut"], 1), pred_gate_lut=GATE_LUT,
                          pred_kan_lut=round(p["pred_kan_lut"], 1),
                          pred_mf_lut=round(p["pred_mf_lut"], 1), pred_dsp=int(p["pred_dsp"]), pred_bram=0,
                          pred_period_ns=round(p["pred_period_ns"], 4), pred_meets_3255=p["pred_meets_307"],
                          cycles=p["cycles"], pred_decision_latency_ns_at_307=round(p["decision_latency_ns_at_307"], 3),
                          argmax_option=p["argmax_option"],
                          model="kanele_core.measured_predictors: additive KAN + sum(MF) + argmax LUTs, "
                                f"+ {GATE_LUT} LUT window gate; binary 307.2 MHz timing call"))
    assert rows, "no design could be packed"
    with open(os.path.join(sw, "configs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    rl = runlist_from_configs(sw)
    with open(os.path.join(sw, "runlist.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["run_id", "launch_dir", "tcl", "report_dir", "priority"]); w.writeheader()
        for r in rl:
            w.writerow(dict(r, priority=0))
    json.dump({"sweep": sweep, "all_pass": True, "n_designs": len(rows), "skipped": skipped,
               "simulated": bool(sim), "prediction": "each tree's prediction.json (rtl/emit_mq_design.py)"},
              open(os.path.join(sw, "verify_report.json"), "w"), indent=1)
    with open(os.path.join(out, "PREDICTIONS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(preds[0].keys())); w.writeheader(); w.writerows(preds)
    shutil.copy(os.path.join(HERE, "run_campaign.py"), out)
    shutil.copy(os.path.join(REPO, "rtl", "collect_sweep_results.py"), out)
    json.dump({"bundle": os.path.basename(out), "built": datetime.now().astimezone().isoformat(timespec="seconds"),
               "part": part, "clock_ns": float(clock),
               "runs": {sweep: len(rows)}, "designs": {r["run_id"]: r["checkpoint"] for r in rows},
               "skipped": skipped,
               "configuration": {"kan_output_register": "after saturation", "mf_use_dsp": True,
                                 "mf_keep_hierarchy": True, "n_add": 4, "rom_latency": 0,
                                 "argmax": "cost-model pick",
                                 "synth_top": "top_readout_mq_axi (window gate + chain)",
                                 "timed_inputs": ["s_axis_tvalid", "shot_start"]}},
              open(os.path.join(out, "BUNDLE_MANIFEST.json"), "w"), indent=1)
    open(os.path.join(out, "RUNME.md"), "w").write(f"""# {os.path.basename(out)} - OOC implementation bundle

{len(rows)} full-chain run(s) under `{sweep}/`, part {part}, clock constraint {clk_s} ns
(achieved period = constraint - WNS; a design meets 307.2 MHz iff it is <= 3.255 ns).
Predictions (written before any result): `PREDICTIONS.csv`.

    python3 run_campaign.py --root . --jobs 4        # resumable; skips finished runs
    python3 run_campaign.py --root . --status
    python3 collect_sweep_results.py {sweep} --out results.csv

Do not edit design files. A failing WNS is a result, not an error.
""")
    if make_tar:
        tb = out + ".tar.gz"
        with tarfile.open(tb, "w:gz") as tar:
            for n_ in sorted(os.listdir(out)):
                tar.add(os.path.join(out, n_), arcname=n_)
        h = hashlib.sha256(open(tb, "rb").read()).hexdigest()
        open(tb + ".sha256", "w").write(f"{h}  {os.path.basename(tb)}\n")
        print(f"[bundle] {tb} ({os.path.getsize(tb) / 1e6:.2f} MB) sha256 {h}")
    print(f"[bundle] {len(rows)} run(s); skipped {len(skipped)}")
    for p in preds:
        print(p["run_id"], p["pred_lut"], p["pred_dsp"], p["cycles"], p["pred_meets_3255"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trees", nargs="+", help="trees emitted by rtl/emit_mq_design.py")
    ap.add_argument("--out", required=True, help="bundle directory (recreated)")
    ap.add_argument("--names", nargs="*", default=None, help="run ids, one per tree")
    ap.add_argument("--sweep", default="CHAINS")
    ap.add_argument("--clock", type=float, default=3.0, help="OOC clock constraint (ns)")
    ap.add_argument("--part", default=PART)
    ap.add_argument("--hdl_python", default=os.environ.get("QK_HDL_PYTHON"),
                    help="python with pyverilator (default $QK_HDL_PYTHON or this python)")
    ap.add_argument("--ghdl", default=os.environ.get("GHDL", "ghdl"))
    ap.add_argument("--no_tar", action="store_true")
    ap.add_argument("--sim", action="store_true", help="simulate each tree (GHDL + L2 ladder) before packing it")
    a = ap.parse_args(argv)
    return build(a.trees, a.out, a.names, a.sweep, a.clock, a.part, a.hdl_python, a.ghdl, not a.no_tar, a.sim)


if __name__ == "__main__":
    main()
