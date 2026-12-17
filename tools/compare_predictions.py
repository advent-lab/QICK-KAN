#!/usr/bin/env python3
"""Predicted vs implemented hardware for a finished Vivado bundle.

  python tools/compare_predictions.py BUNDLE [--sweep CHAINS] [--only RUN ...]

BUNDLE is a directory built by vivado/build_bundle.py after vivado/run_campaign.py has run in it.
For each run it reads the prediction (BUNDLE/PREDICTIONS.csv) and the post-route reports
(BUNDLE/<SWEEP>/<run>/post_impl_util_hier.rpt, post_impl_timing.rpt) and prints:

  LUT    the pipeline (total LUTs minus the window gate, u_gate) against the cost model's
         prediction; the window gate (19-24 LUT) is reported separately and left out, as in the
         paper's Table 9
  DSP    implemented against predicted
  clk    achievable period = constraint - WNS; meets 307.2 MHz iff <= 3.255 ns
  cycles decision latency in cycles (from the emitted design, as priced)
"""

import argparse
import csv
import os
import re
import sys

QICK_NS = 3.255


def hier_luts(path):
    """Total LUTs of the top, u_top and u_gate rows of a hierarchical utilization report."""
    out, header = {}, None
    for line in open(path, errors="ignore"):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None and "Instance" in cells and "Total LUTs" in cells:
            header = cells
            continue
        if header is None or len(cells) < len(header):
            continue
        inst = line.split("|")[1]
        depth = (len(inst) - len(inst.lstrip(" "))) // 2
        name = cells[header.index("Instance")]
        lut, dsp = int(cells[header.index("Total LUTs")]), int(cells[header.index("DSP Blocks")])
        if depth == 0 and "top" not in out:
            out["top"] = (lut, dsp)
        elif depth == 1 and name in ("u_top", "u_gate"):
            out[name] = (lut, dsp)
    return out


def wns(path):
    text = open(path, errors="ignore").read()
    m = re.search(r"WNS\(ns\)\s+TNS\(ns\).*?\n\s*-+.*?\n\s*(-?[0-9.]+)", text, re.S)
    return float(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bundle")
    ap.add_argument("--sweep", default="CHAINS")
    ap.add_argument("--only", nargs="*", default=None, help="run ids to include (default: all)")
    a = ap.parse_args()
    preds = [p for p in csv.DictReader(open(os.path.join(a.bundle, "PREDICTIONS.csv")))
             if a.only is None or p["run_id"] in a.only]
    tcl_clock = {}
    print(f"{'run':40s} {'pred LUT':>9s} {'impl LUT':>9s} {'err %':>7s} {'gate':>5s} {'DSP p/i':>8s} "
          f"{'clk ns':>7s} {'307.2':>6s} {'cycles':>6s}")
    errs, missing, fails = [], [], []
    for p in preds:
        d = os.path.join(a.bundle, a.sweep, p["run_id"])
        hier, tim = os.path.join(d, "post_impl_util_hier.rpt"), os.path.join(d, "post_impl_timing.rpt")
        if not (os.path.exists(hier) and os.path.exists(tim)):
            missing.append(p["run_id"])
            continue
        h = hier_luts(hier)
        if p["run_id"] not in tcl_clock:
            t = open(os.path.join(d, "synth_ooc.tcl")).read()
            tcl_clock[p["run_id"]] = float(re.search(r"create_clock[^\n]*-period ([0-9.]+)", t).group(1))
        clk = tcl_clock[p["run_id"]] - wns(tim)
        pred = float(p["pred_chain_lut"])
        gate = h.get("u_gate", (0, 0))[0]
        impl = h["top"][0] - gate
        err = 100.0 * (pred - impl) / impl
        errs.append(err)
        dsp_ok = int(float(p["pred_dsp"])) == h["top"][1]
        meets = clk <= QICK_NS
        if not (dsp_ok and meets):
            fails.append(p["run_id"])
        print(f"{p['run_id']:40s} {pred:9.0f} {impl:9d} {err:+7.1f} {gate:5d} {p['pred_dsp']:>3s}/{h['top'][1]:<4d} "
              f"{clk:7.3f} {'yes' if meets else 'NO':>6s} {p['cycles']:>6s}")
    if errs:
        print(f"\nLUT prediction error over {len(errs)} runs: mean |err| {sum(map(abs, errs)) / len(errs):.2f} %, "
              f"max |err| {max(map(abs, errs)):.2f} %")
    if missing:
        print(f"no reports yet for {len(missing)} run(s): {', '.join(missing)}")
    if fails:
        print(f"DSP mismatch or 307.2 MHz missed: {', '.join(fails)}")
    sys.exit(1 if (fails or missing) else 0)


if __name__ == "__main__":
    main()
