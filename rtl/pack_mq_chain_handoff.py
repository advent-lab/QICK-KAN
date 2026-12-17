#!/usr/bin/env python3
"""Packaging for full-chain out-of-context Vivado runs."""

import os
import csv
import sys
import json
import shutil
import argparse
import subprocess
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import qk_config  # noqa: E402

PART = os.environ.get("QK_PART") or "xczu49dr-ffvf1760-2-e"   # $QK_PART overrides

TCL = """# Multi-qubit full-chain OOC ({nq} qubits, {clk} ns constraint)
# Clock = {clk} - WNS; decision latency cycles in configs.csv.
set DIR [file dirname [file normalize [info script]]]
cd $DIR
foreach f [glob -nocomplain $DIR/mem_src/*.mem] {{ file copy -force $f $DIR/ }}
if {{[llength [glob -nocomplain $DIR/*.mem]] != {n_mem}}} {{ error "expected {n_mem} .mem files in $DIR" }}
create_project -in_memory -part {part}
{reads}
foreach f [glob -nocomplain $DIR/*.mem] {{
    add_files -norecurse $f
    set_property used_in_synthesis true [get_files $f]
}}
synth_design -mode out_of_context -top {top} -part {part} \\
    -directive PerformanceOptimized -retiming
create_clock -period {clk} -name clk [get_ports clk]
# Time the DECISION ports: with output ports unconstrained, combinational
# logic that ends at a port (a 0-cycle argmax) would fall out of WNS.
# Registered outputs are unaffected.
set_output_delay -clock clk 0.0 [get_ports {{state state_valid}}]
{input_delay}opt_design
place_design
phys_opt_design
route_design
report_utilization -file $DIR/post_impl_util.rpt
report_utilization -hierarchical -file $DIR/post_impl_util_hier.rpt
report_timing_summary -max_paths 20 -file $DIR/post_impl_timing.rpt
report_power -file $DIR/post_impl_power.rpt
"""

RUNME = """# {sweep} - multi-qubit full-chain OOC runs  [{date}]

The composed {nq}-qubit chain: {npp} preprocessors + KAN core + {ncls}-class
argmax in one netlist, at the clock constraints below. Source tree: `{tree}`
(KAN options {options}; argmax {argmax}).

| run_id | constraint | decision latency (cycles) |
|---|---|---|
{rows}

Decision latency = {cycles} cycles (last used sample of the slowest
preprocessor -> decision), verified in simulation before packing.
**Quote latency as cycles x (constraint - WNS).** A failing WNS at a tight
constraint is a result, not an error; do not edit design files.

Run: `cd <run_id> && vivado -mode batch -source synth_ooc.tcl -log vivado.log -nojournal`
(or `run_campaign.py`, which reads runlist.csv).
"""


def ladder(tree, gap_prob="0.3"):
    """Re-run the multi-qubit L2 ladder on the tree; refuse to pack if it fails."""
    cmd = [sys.executable, os.path.join(HERE, "sim", "test_mq_tree_pyverilator.py"),
           tree, gap_prob]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=os.path.join(HERE, "sim"))
    lines = [l for l in (r.stdout + r.stderr).splitlines()
             if l.startswith(("PASS", "FAIL", "ALL"))]
    ok = r.returncode == 0 and not any(l.startswith("FAIL") for l in lines)
    print(f"[ladder] test_mq_tree_pyverilator: rc {r.returncode}; "
          + " | ".join(lines[-3:]), flush=True)
    if not ok:
        print((r.stdout + r.stderr)[-3000:], flush=True)
    return ok, lines


def collect(tree, man):
    """The design files of a multi-qubit tree, in read order.

    SystemVerilog: every preprocessor, the N-class argmax, the top.
    VHDL: the KANELE core (packages, LUT_*, KAN) + the flat wrapper. KANELE's
    own top.vhd is NOT read; kan_flat.vhd replaces it.
    .mem: the preprocessors' folded weights + every KAN truth table."""
    pre_dir = os.path.join(tree, "preproc")
    top_dir = os.path.join(tree, "top")
    kan_src = os.path.join(tree, "kan", "firmware", "src")
    kan_mem = os.path.join(tree, "kan", "firmware", "mem")
    pps = sorted(f for f in os.listdir(pre_dir) if f.endswith(".sv"))
    argmax = man["argmax"]["module"] + ".sv"
    sv = ([os.path.join(pre_dir, f) for f in pps]
          + [os.path.join(top_dir, argmax), os.path.join(top_dir, "top_readout_mq.sv")])
    vhd = ([os.path.join(kan_src, f) for f in ["PkgLUT.vhd", "PkgKAN.vhd"]
            + sorted(f for f in os.listdir(kan_src) if f.startswith("LUT_"))
            + ["KAN.vhd"]]
           + [os.path.join(top_dir, "kan_flat.vhd")])
    mems = ([os.path.join(pre_dir, f) for f in sorted(os.listdir(pre_dir)) if f.endswith(".mem")]
            + [os.path.join(kan_mem, f) for f in sorted(os.listdir(kan_mem))])
    for f in sv + vhd + mems:
        assert os.path.exists(f), f"missing design file: {f}"
    return sv, vhd, mems, len(pps)


def pack(tree, sweep="CHAIN", out_dir=None, clocks=(3.0,), gap_prob="0.3", part=PART,
         skip_ladder=False, synth_top="wrapper"):
    """Pack one tree into <out_dir>/<sweep>/; returns that directory."""
    out_dir = out_dir or os.path.join(qk_config.RUN_ROOT, "chains")
    tree = os.path.realpath(tree)
    man = json.load(open(os.path.join(tree, "manifest.json")))

    if skip_ladder:
        print("[ladder] SKIPPED by --skip_ladder")
        verdicts = ["SKIPPED (--skip_ladder)"]
    else:
        ok, verdicts = ladder(tree, gap_prob)
        if not ok:
            raise SystemExit("REFUSING TO PACK: multi-qubit L2 ladder failed")

    sv, vhd, mems, npp = collect(tree, man)
    dec = man["decision_latency_cycles"]
    cycles = dec["mq_folded"] if isinstance(dec, dict) else dec
    nq = len(man["layout"])
    ncls = int(man["kan_layers"][-1])

    root = os.path.join(out_dir, sweep)
    if os.path.exists(root):
        shutil.rmtree(root)
    os.makedirs(root)
    wrapper = os.path.join(tree, "top", "top_readout_mq_axi.sv")
    extra = [wrapper] if os.path.exists(wrapper) else []
    top, input_delay = "top_readout_mq", ""
    if synth_top == "wrapper":
        # the gated wrapper is the design: read and synthesize it, and time its
        # framing inputs (unconstrained, the port -> gate -> MF enable path
        # would not be timed)
        assert extra and "shot_start" in open(wrapper).read(), "tree has no gated wrapper"
        sv, extra = sv + extra, []
        top = "top_readout_mq_axi"
        input_delay = ("# Time the framing inputs: port -> window gate -> MF enables.\n"
                       "set_input_delay -clock clk 0.0 [get_ports {s_axis_tvalid shot_start}]\n")
    else:
        assert synth_top == "chain", synth_top

    rows = []
    for clk in clocks:
        rid = f"mq_{clk:.1f}ns".replace(".", "p")
        d = os.path.join(root, rid)
        os.makedirs(os.path.join(d, "mem_src"))
        for f in sv + vhd + extra:
            shutil.copy(f, d)
        for f in mems:
            shutil.copy(f, os.path.join(d, "mem_src"))
        reads = "\n".join([f"read_verilog -sv $DIR/{os.path.basename(f)}" for f in sv]
                          + [f"read_vhdl $DIR/{os.path.basename(f)}" for f in vhd])
        open(os.path.join(d, "synth_ooc.tcl"), "w").write(TCL.format(
            nq=nq, clk=clk, part=part, reads=reads, top=top, n_mem=len(mems), input_delay=input_delay))
        rows.append(dict(run_id=rid, cls="FULL_CHAIN_MQ", sweep=sweep, variant="mq_folded",
                         top=top, io="io_free+framing_inputs_timed" if input_delay else "io_free",
                         clock_ns=clk, part=part,
                         decision_latency_cycles=cycles,
                         n_qubits=nq, n_preproc=npp, classes=ncls,
                         layers="-".join(str(x) for x in man["kan_layers"]),
                         layers_bitwidth="-".join(str(x) for x in man["kan_layers_bitwidth"]),
                         n_add=man.get("kan_options", {}).get("n_add"),
                         rom_latency=man.get("kan_options", {}).get("rom_latency"),
                         argmax_levels=man["argmax"]["levels_per_stage"],
                         argmax_latency=man["argmax"]["latency"],
                         launch_dir=rid, tcl="synth_ooc.tcl", report_dir=rid))
    with open(os.path.join(root, "configs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    json.dump({"sweep": sweep, "tree": tree,
               "generated": datetime.now().isoformat(timespec="seconds"),
               "all_pass": True, "ladder": verdicts, "synth_top": top,
               "window_gate": man.get("window_gate"),
               "options": man.get("kan_options"), "argmax": man["argmax"],
               "decision_latency_cycles": cycles, "n_design_files": len(sv) + len(vhd),
               "n_mem": len(mems)},
              open(os.path.join(root, "verify_report.json"), "w"), indent=1)
    table = "\n".join(f"| {r['run_id']} | {r['clock_ns']} ns | {r['decision_latency_cycles']} |"
                      for r in rows)
    open(os.path.join(root, "RUNME.md"), "w").write(RUNME.format(
        sweep=sweep, date=datetime.now().strftime("%Y-%m-%d %H:%M"), tree=tree,
        nq=nq, npp=npp, ncls=ncls, options=json.dumps(man.get("kan_options")),
        argmax=json.dumps(man["argmax"]), rows=table, cycles=cycles))
    size = sum(os.path.getsize(os.path.join(dp, f))
               for dp, _, fs in os.walk(root) for f in fs) / 1e6
    print(f"[pack] {sweep}: {len(rows)} runs at {list(clocks)} ns, "
          f"{len(sv)} SV + {len(vhd)} VHDL + {len(mems)} .mem each, "
          f"{cycles} cycles, {size:.1f} MB -> {root}")
    return root


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("tree")
    ap.add_argument("--sweep", default="CHAIN", help="name of the output directory under --out_dir")
    ap.add_argument("--out_dir", default=os.path.join(qk_config.RUN_ROOT, "chains"))
    ap.add_argument("--clocks", type=float, nargs="+", default=[3.0],
                    help="OOC constraints (ns); 3.0 is the fit basis (clk_min = 3.0 - WNS, meets 307.2 MHz iff <= 3.255)")
    ap.add_argument("--gap_prob", default="0.3")
    ap.add_argument("--part", default=PART, help="FPGA part")
    ap.add_argument("--synth_top", choices=["wrapper", "chain"], default="wrapper",
                    help="wrapper: the gated top_readout_mq_axi (default); chain: top_readout_mq without the gate")
    ap.add_argument("--skip_ladder", action="store_true",
                    help="ONLY for re-packing a tree whose ladder passed in this same session")
    args = ap.parse_args(argv)
    return pack(args.tree, args.sweep, args.out_dir, args.clocks, args.gap_prob, args.part, args.skip_ladder,
                args.synth_top)


if __name__ == "__main__":
    main()
