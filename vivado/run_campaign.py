#!/usr/bin/env python3
"""
run_campaign.py - parallel, resumable Vivado OOC runner for a bundle built by
vivado/build_bundle.py. Python 3.8+ stdlib only.

Every sweep directory holds a runlist.csv:
    run_id,launch_dir,tcl,report_dir,priority
(paths relative to the sweep directory). A run is DONE when
<report_dir>/post_impl_util.rpt and post_impl_timing.rpt both exist and are
non-empty; done runs are skipped, so the runner is safe to re-launch after a
crash, a timeout or a reboot. Status goes to campaign_status.csv (appended,
last row per run wins).

Usage:
  python3 run_campaign.py --root . --jobs 6                 # everything
  python3 run_campaign.py --root . --sweeps CHAINS --jobs 4  # a subset
  python3 run_campaign.py --root . --dry_run                # list only
  python3 run_campaign.py --root . --status                 # summary
"""

import os
import csv
import sys
import time
import shutil
import argparse
import subprocess
import concurrent.futures as cf
from datetime import datetime

STATUS = "campaign_status.csv"
FIELDS = ["time", "sweep", "run_id", "status", "wall_s", "exit_code",
          "n_errors", "note"]


def done(sweep_dir, row):
    rd = os.path.join(sweep_dir, row["report_dir"])
    return all(os.path.isfile(os.path.join(rd, f)) and
               os.path.getsize(os.path.join(rd, f)) > 0
               for f in ("post_impl_util.rpt", "post_impl_timing.rpt"))


def discover(root, sweeps):
    runs = []
    for name in sorted(os.listdir(root)):
        sd = os.path.join(root, name)
        rl = os.path.join(sd, "runlist.csv")
        if not os.path.isfile(rl) or (sweeps and name not in sweeps):
            continue
        for row in csv.DictReader(open(rl)):
            runs.append((int(row.get("priority") or 9), name, sd, row))
    runs.sort(key=lambda t: (t[0], t[1], t[3]["run_id"]))
    return runs


def log_status(root, rec):
    path = os.path.join(root, STATUS)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(rec)


def run_one(vivado, sweep, sweep_dir, row, timeout_s):
    launch = os.path.join(sweep_dir, row["launch_dir"])
    tcl = row["tcl"]
    if not os.path.isfile(os.path.join(launch, tcl)):
        return dict(status="failed", exit_code="", n_errors="",
                    note=f"missing {row['launch_dir']}/{tcl}", wall_s=0)
    cmd = [vivado, "-mode", "batch", "-source", tcl,
           "-log", "vivado.log", "-journal", "vivado.jou", "-notrace"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=launch, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=timeout_s)
        code = p.returncode
        status = "done" if (code == 0 and done(sweep_dir, row)) else "failed"
        note = "" if status == "done" else "vivado exit %s / reports missing" % code
    except subprocess.TimeoutExpired:
        code, status, note = "", "timeout", f"exceeded {timeout_s}s"
    n_err, first_err = 0, ""
    logp = os.path.join(launch, "vivado.log")
    if os.path.isfile(logp):
        with open(logp, errors="replace") as f:
            for line in f:
                if line.startswith("ERROR:"):
                    n_err += 1
                    first_err = first_err or line.strip()[:160]
    if status != "done" and first_err:
        note = first_err          # the actual cause beats "exit 1"
    return dict(status=status, exit_code=code, n_errors=n_err, note=note,
                wall_s=round(time.time() - t0))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--sweeps", nargs="*", default=None)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--timeout_h", type=float, default=4.0)
    ap.add_argument("--vivado", default=shutil.which("vivado") or "vivado")
    ap.add_argument("--dry_run", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--retry_failed", action="store_true",
                    help="re-run runs whose last status was failed/timeout")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    runs = discover(root, args.sweeps)

    if args.status or args.dry_run:
        tot = {}
        for _, sweep, sd, row in runs:
            k = "done" if done(sd, row) else "todo"
            tot.setdefault(sweep, {"done": 0, "todo": 0})[k] += 1
            if args.dry_run and k == "todo":
                print(f"{sweep:<6} {row['run_id']:<34} cd {row['launch_dir']} && "
                      f"vivado -mode batch -source {row['tcl']}")
        for s, c in tot.items():
            print(f"[status] {s:<6} done {c['done']:>4}  todo {c['todo']:>4}")
        return

    last = {}
    sp = os.path.join(root, STATUS)
    if os.path.exists(sp):
        for r in csv.DictReader(open(sp)):
            last[(r["sweep"], r["run_id"])] = r["status"]
    todo = []
    for _, sweep, sd, row in runs:
        if done(sd, row):
            continue
        if last.get((sweep, row["run_id"])) in ("failed", "timeout") and not args.retry_failed:
            continue
        todo.append((sweep, sd, row))
    print(f"[campaign] {len(todo)} runs to do, {args.jobs} parallel, vivado={args.vivado}",
          flush=True)

    with cf.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(run_one, args.vivado, s, sd, row, int(args.timeout_h * 3600)):
                (s, row) for s, sd, row in todo}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            s, row = futs[fut]
            rec = fut.result()
            rec.update(time=datetime.now().isoformat(timespec="seconds"),
                       sweep=s, run_id=row["run_id"])
            log_status(root, rec)
            print(f"[{i}/{len(todo)}] {s}/{row['run_id']}: {rec['status']} "
                  f"({rec['wall_s']}s) {rec['note']}", flush=True)


if __name__ == "__main__":
    main()
