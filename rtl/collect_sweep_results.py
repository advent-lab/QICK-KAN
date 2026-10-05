#!/usr/bin/env python3
"""Vivado implementation report extraction for OOC sweep bundles."""

import os
import re
import csv
import sys
import argparse

REQUIRED = ("prim_lut", "prim_ff", "prim_dsp", "wns_ns")


# ---------------------------------------------------------------------------
# generic ASCII-table reader
# ---------------------------------------------------------------------------
def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def read_tables(text):
    """All '+---+' framed tables: list of (header cells, [row cells])."""
    lines = text.splitlines()
    tables, i = [], 0
    while i < len(lines):
        if lines[i].startswith("+-") and i + 2 < len(lines) and lines[i + 1].startswith("|") \
                and lines[i + 2].startswith("+-"):
            header = _cells(lines[i + 1])
            rows, j = [], i + 3
            while j < len(lines) and (lines[j].startswith("|") or lines[j].startswith("+-")):
                if lines[j].startswith("|"):
                    rows.append(_cells(lines[j]))
                j += 1
            tables.append((header, rows))
            i = j
        else:
            i += 1
    return tables


def _num(s):
    s = str(s).strip().replace(",", "")
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return None


def header_field(text, name):
    m = re.search(rf"^\|\s*{re.escape(name)}\s*:\s*(.+?)\s*$", text, re.M)
    return m.group(1) if m else None


# ---------------------------------------------------------------------------
# utilization
# ---------------------------------------------------------------------------
SITE_KEYS = {  # output field -> accepted "Site Type" names (UltraScale+ | 7-series)
    "prim_lut": ("CLB LUTs", "Slice LUTs"),
    "lut_logic": ("LUT as Logic",),
    "lut_mem": ("LUT as Memory",),
    "prim_ff": ("CLB Registers", "Slice Registers"),
    "prim_dsp": ("DSPs",),
    "prim_bram_tile": ("Block RAM Tile",),
    "prim_bram36": ("RAMB36/FIFO", "RAMB36/FIFO*"),
    "prim_bram18": ("RAMB18",),
    "prim_uram": ("URAM",),
    "prim_carry": ("CARRY8", "CARRY4"),
}
HIER_KEYS = {  # hierarchical report column names -> output field
    "prim_lut": ("Total LUTs",), "lut_logic": ("Logic LUTs",),
    "lut_mem": ("LUTRAMs",), "lut_srl": ("SRLs",), "prim_ff": ("FFs",),
    "prim_bram36": ("RAMB36",), "prim_bram18": ("RAMB18",), "prim_uram": ("URAM",),
    "prim_dsp": ("DSP Blocks", "DSP48 Blocks", "DSPs"),
}


def parse_util(path):
    """Summary layout: the first occurrence of each Site Type (sections 1-4)
    in any table whose header has 'Site Type' and 'Used'. Hierarchical
    layout: the first data row (the top instance)."""
    try:
        text = open(path, errors="ignore").read()
    except OSError:
        return None
    out = {"device": header_field(text, "Device"),
           "tool_version": header_field(text, "Tool Version"),
           "design_state": header_field(text, "Design State")}
    found = False
    for header, rows in read_tables(text):
        if "Site Type" in header and "Used" in header:
            ks, ku = header.index("Site Type"), header.index("Used")
            for r in rows:
                if len(r) <= max(ks, ku):
                    continue
                site = r[ks].rstrip("*").strip()
                for field, names in SITE_KEYS.items():
                    if field not in out and site in [n.rstrip("*") for n in names]:
                        out[field] = _num(r[ku])
                        found = True
        elif "Ref Name" in header and "Used" in header:     # Primitives table
            kr, ku = header.index("Ref Name"), header.index("Used")
            for r in rows:
                if len(r) > max(kr, ku) and r[kr] in ("CARRY8", "CARRY4"):
                    out.setdefault("prim_carry", _num(r[ku]))
        elif "Instance" in header and any(h in header for h in ("Total LUTs", "FFs")) \
                and rows and "prim_lut" not in out:
            top = rows[0]
            for field, names in HIER_KEYS.items():
                for n in names:
                    if n in header and header.index(n) < len(top):
                        out.setdefault(field, _num(top[header.index(n)]))
                        found = True
            out["layout"] = "hierarchical"
    out.setdefault("layout", "summary")
    return out if found else None


# ---------------------------------------------------------------------------
# timing
# ---------------------------------------------------------------------------
TIMING_COLS = {"WNS(ns)": "wns_ns", "TNS(ns)": "tns_ns",
               "TNS Failing Endpoints": "tns_failing_endpoints",
               "WHS(ns)": "whs_ns", "THS(ns)": "ths_ns",
               "THS Failing Endpoints": "ths_failing_endpoints",
               "WPWS(ns)": "wpws_ns"}


def parse_timing(path):
    """'Design Timing Summary': header names split on 2+ spaces, matched to
    the value row (after the dashes row) by position among header names."""
    try:
        lines = open(path, errors="ignore").read().splitlines()
    except OSError:
        return None
    out = {}
    for i, ln in enumerate(lines):
        if "WNS(ns)" in ln and "TNS(ns)" in ln:
            names = re.split(r"\s{2,}", ln.strip())
            for j in range(i + 1, min(i + 5, len(lines))):
                toks = lines[j].split()
                if toks and not set("".join(toks)) <= set("-"):
                    if len(toks) == len(names):
                        for n, t in zip(names, toks):
                            if n in TIMING_COLS:
                                out[TIMING_COLS[n]] = _num(t)
                    break
            break
    for i, ln in enumerate(lines):
        if ln.startswith("Clock") and "Period(ns)" in ln:
            names = re.split(r"\s{2,}", ln.strip())
            for j in range(i + 1, min(i + 6, len(lines))):
                toks = lines[j].split()
                if toks and not set(toks[0]) <= set("-"):
                    # Clock  {rise fall}  Period  Frequency  -> waveform is 2 tokens
                    m = re.match(r"(\S+)\s+\{[^}]*\}\s+([\d.]+)\s+([\d.]+)", lines[j].strip())
                    if m:
                        out["clock_name"] = m.group(1)
                        out["period_ns"] = float(m.group(2))
                    break
            break
    if "no clocks found" in " ".join(lines).lower() or not out:
        out.setdefault("timing_note", "no constrained clock in report")
    return out or None


# ---------------------------------------------------------------------------
# power
# ---------------------------------------------------------------------------
POWER_ROWS = {"Total On-Chip Power (W)": "total_power_w", "Dynamic (W)": "dynamic_w",
              "Device Static (W)": "static_w"}


def parse_power(path):
    try:
        text = open(path, errors="ignore").read()
    except OSError:
        return None
    out = {}
    for line in text.splitlines():       # the summary table has no header row
        if line.startswith("|"):
            r = _cells(line)
            if len(r) >= 2 and r[0] in POWER_ROWS and POWER_ROWS[r[0]] not in out:
                out[POWER_ROWS[r[0]]] = _num(r[1])
    return out or None


def parse_log(path):
    try:
        text = open(path, errors="ignore").read()
    except OSError:
        return None
    return {"log_errors": len(re.findall(r"^ERROR:", text, re.M)),
            "log_readmem_problem": int(bool(re.search(
                r"could not open \$readmem|readmem.*(not found|cannot open)", text, re.I)))}


# ---------------------------------------------------------------------------
# sweep collection
# ---------------------------------------------------------------------------
def collect(sweep_dir):
    sweep_dir = os.path.abspath(sweep_dir)
    sweep = os.path.basename(os.path.normpath(sweep_dir))
    cfg_path = os.path.join(sweep_dir, "configs.csv")
    configs = []
    if os.path.exists(cfg_path):
        with open(cfg_path) as f:
            configs = list(csv.DictReader(f))
    by_id = {c["run_id"]: c for c in configs}
    dirs = sorted(e for e in os.listdir(sweep_dir)
                  if os.path.isdir(os.path.join(sweep_dir, e)) and not e.startswith("."))
    run_ids = [c["run_id"] for c in configs] + [d for d in dirs if d not in by_id and
               any(os.path.exists(os.path.join(sweep_dir, d, f)) for f in
                   ("synth_ooc.tcl", "post_impl_util.rpt"))]
    rows = []
    for rid in run_ids:
        row = dict(by_id.get(rid, {"run_id": rid}))
        # optional configs column: reports may live elsewhere than the run dir
        d = os.path.join(sweep_dir, row.get("report_dir") or rid)
        row.setdefault("sweep", sweep)
        util = parse_util(os.path.join(d, "post_impl_util.rpt")) or \
            parse_util(os.path.join(d, "post_impl_util_hier.rpt"))
        tim = parse_timing(os.path.join(d, "post_impl_timing.rpt"))
        pw = parse_power(os.path.join(d, "post_impl_power.rpt"))
        lg = parse_log(os.path.join(d, "vivado.log"))
        for part in (util, tim, pw, lg):
            if part:
                row.update(part)
        clock = _num(row.get("period_ns")) or _num(row.get("clock_ns"))
        if row.get("wns_ns") is not None and clock is not None:
            row["achievable_clk_ns"] = round(clock - row["wns_ns"], 4)
        if row.get("prim_lut") is not None and row.get("prim_dsp") is not None:
            row["area_equiv"] = row["prim_lut"] + 32 * row["prim_dsp"]
        if rid not in by_id:
            status = "unknown_config"
        elif util is None and tim is None:
            status = "missing"
        elif any(row.get(k) is None for k in REQUIRED):
            status = "partial"
        elif row.get("log_readmem_problem"):
            status = "bad_readmem"
        else:
            status = "ok"
        if status == "ok" and row.get("part") and row.get("device") and \
                row["device"] != row["part"]:
            status = "wrong_part"
        row["status"] = status
        rows.append(row)
    return rows


def write_csv(rows, out):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep_dirs", nargs="+")
    ap.add_argument("--out", default=None)
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args(argv)
    if len(args.sweep_dirs) > 1 and not args.merge:
        ap.error("several sweep dirs need --merge")
    rows = []
    for sd in args.sweep_dirs:
        rs = collect(sd)
        rows += rs
        ok = sum(r["status"] == "ok" for r in rs)
        print(f"{os.path.basename(os.path.normpath(sd))}: {ok}/{len(rs)} ok "
              + " ".join(f"{s}={sum(r['status'] == s for r in rs)}"
                         for s in sorted({r['status'] for r in rs}) if s != "ok"))
    out = args.out or (os.path.join(args.sweep_dirs[0], "results.csv") if not args.merge
                       else "merged_results.csv")
    write_csv(rows, out)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
