"""Differential-evolution search helpers: process management, logging, and operators."""
import os
import sys
import importlib

if 'imp' not in sys.modules:
    sys.modules['imp'] = importlib

import math
import random
import gc
import datetime
import numbers
import signal

import numpy as np
import yaml

import torch


# -----------------------
# GPU cleanup
# -----------------------
def _descendant_pids(root_pid):
    """PIDs of all live descendants of root_pid, via /proc ppid chains."""
    children = {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            with open(f"/proc/{d}/stat") as f:
                # field 4 is ppid; comm (field 2) may contain spaces but is
                # parenthesized — split after the closing paren.
                stat = f.read()
            ppid = int(stat.rsplit(")", 1)[1].split()[1])
        except Exception:
            continue
        children.setdefault(ppid, []).append(int(d))
    out, stack = [], [root_pid]
    while stack:
        p = stack.pop()
        for c in children.get(p, []):
            out.append(c)
            stack.append(c)
    return out


def gpu_cleanup(reason="unspecified"):
    """
    Kill this process's own descendants (loky workers) that may hold GPU
    memory after the parent dies. Never touches unrelated processes.
    Set KANELE_NO_GPU_CLEANUP=1 to skip killing entirely.
    """
    my_pid = os.getpid()
    print(f"\n[GPU CLEANUP] Triggered ({reason}). Child-only cleanup (pid={my_pid})...")

    try:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    gc.collect()

    if os.environ.get("KANELE_NO_GPU_CLEANUP", "0") == "1":
        print("[GPU CLEANUP] KANELE_NO_GPU_CLEANUP=1 — skipping child kills.")
        return

    killed = 0
    for pid in _descendant_pids(my_pid):
        try:
            with open(f"/proc/{pid}/cmdline") as f:
                cmd = f.read().replace("\x00", " ")[:120]
        except Exception:
            cmd = "(unknown)"
        try:
            os.kill(pid, signal.SIGKILL)
            killed += 1
            print(f"[GPU CLEANUP] Killed child PID {pid}: {cmd}")
        except (ProcessLookupError, PermissionError):
            pass
        except Exception as e:
            print(f"[GPU CLEANUP] Could not kill child PID {pid}: {e}")
    print(f"[GPU CLEANUP] Done. Killed {killed} descendant(s); no unrelated processes touched.")


def _signal_handler(signum, frame):
    """Handle SIGINT/SIGTERM gracefully — clean up GPUs before exiting."""
    sig_name = signal.Signals(signum).name if hasattr(signal, 'Signals') else str(signum)
    gpu_cleanup(reason=f"signal {sig_name}")
    sys.exit(128 + signum)


# Register signal handlers so Ctrl+C and kill clean up GPUs
signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)

# Adder-tree fan-in and LUT model of the legacy KAN predictor (used only by
# DE_MQ_COST_MODEL=legacy); the search CLI sets these.
KAN_N_ADD = max(2, int(os.environ.get("DE_KAN_N_ADD", "2")))
KAN_LUT_MODEL = os.environ.get("DE_KAN_LUT_MODEL", "linear_no_intercept")


# ------------------------
# Robust YAML helpers
# ------------------------
def _safe_serialize(obj, _depth=0, _max_list=20):
    if _depth > 12: return str(obj)
    if obj is None or isinstance(obj, (str, bool)): return obj
    if isinstance(obj, numbers.Number):
        try: f = float(obj)
        except Exception: return str(obj)
        if math.isnan(f) or math.isinf(f): return None
        if float(int(f)) == f: return int(f)
        return f
    if isinstance(obj, np.generic):
        try: return _safe_serialize(obj.item(), _depth+1, _max_list)
        except Exception: return None
    if isinstance(obj, np.ndarray):
        flat = obj.flatten()
        out = []
        for i, x in enumerate(flat[:_max_list]):
            out.append(_safe_serialize(x, _depth+1, _max_list))
        if flat.size > _max_list:
            out.append(f"...({int(flat.size - _max_list)} more)")
        return out
    if isinstance(obj, (list, tuple, set)):
        seq = list(obj)
        return [_safe_serialize(x, _depth+1, _max_list) for x in seq[:_max_list]]
    if isinstance(obj, dict):
        return {str(k): _safe_serialize(v, _depth+1, _max_list) for k, v in obj.items()}
    return str(obj)

def make_yaml_entry(iteration, kind, idx, vec, result, cost, info, extra=None):
    it = None if iteration is None else int(iteration)
    ix = None if idx is None else int(idx)
    cost_val = None
    try:
        if cost is not None:
            c = float(cost)
            if not (math.isinf(c) or math.isnan(c)):
                cost_val = float(c)
    except Exception: pass

    entry = {
         "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
         "iteration": it,
         "kind": str(kind),
         "index": ix,
         "cost": cost_val,
         "result": _safe_serialize(result),
         "info": _safe_serialize(info),
    }
    if extra is not None:
        entry["extra"] = _safe_serialize(extra)
    return entry

def append_yaml_entry(entry, log_fname="./de_kanele_log.yaml"):
    os.makedirs(os.path.dirname(os.path.abspath(log_fname)) or ".", exist_ok=True)
    safe_entry = _safe_serialize(entry)
    with open(log_fname, "a", encoding="utf-8") as f:
        f.write("---\n")
        yaml.safe_dump(safe_entry, f, sort_keys=False, default_flow_style=False, allow_unicode=True)

# -----------------------
# Extractors and predictors (single definition in kanele_core). The KAN
# predictor is wrapped so its n_add / LUT-model defaults come from this
# module's KAN_N_ADD / KAN_LUT_MODEL.
# -----------------------
import kanele_core as _core
from kanele_core import (  # noqa: E402,F401
    compute_weights, compute_rmf_weights, quantize_weights,
    extract_features_mf, extract_features_int,
    predict_resources_dp, predict_resources_integrator,
    lut_cost, _KAN_LUT_MODELS, _ceil_log,
)


def predict_resources_kan(layers, layers_bitwidth, active_edges=None,
                          grid_size=None, spline_order=None,
                          n_add=None, model=None, rom_latency=1):
    return _core.predict_resources_kan(
        layers, layers_bitwidth, active_edges=active_edges,
        grid_size=grid_size, spline_order=spline_order,
        n_add=KAN_N_ADD if n_add is None else n_add,
        model=KAN_LUT_MODEL if model is None else model,
        rom_latency=rom_latency)


# ----------------------
# DE operators
# ----------------------
def _midpoint_repair(u_val, parent_val, lo, hi):
    """
    JADE/SHADE-style boundary repair:
      - if u > hi:  return (parent + hi) / 2
      - if u < lo:  return (parent + lo) / 2
      - else:       return u
    Parent value should be in [lo, hi] so the midpoint stays in [lo, hi].
    """
    if u_val > hi:
        return (parent_val + hi) / 2.0
    if u_val < lo:
        return (parent_val + lo) / 2.0
    return u_val


def de_crossover(target, mutant, CR=0.8):
    trial = target.copy()
    L = len(target)
    jrand = random.randrange(L)
    for j in range(L):
        if random.random() < CR or j == jrand:
            trial[j] = mutant[j]
    return trial


def lehmer_mean(S):
    S = np.array(S)
    if len(S) == 0: return 0.5
    return float(np.sum(S**2) / np.sum(S))

def arithmetic_mean(S):
    S = np.array(S)
    if len(S) == 0: return 0.5
    return float(np.mean(S))

class RunLedger:
    def __init__(self):
        self.history = []

    def record(self, gen, evals, best_mean, gen_best, median_fit, success_rate, mu_F, mu_CR, len_S_F, diversity, stag_counter, NP, p, sigma_noise):
        self.history.append({
            "gen": gen,
            "evals": evals,
            "best_mean": float(best_mean),
            "gen_best": float(gen_best),
            "median_fit": float(median_fit),
            "success_rate": float(success_rate),
            "mu_F": float(mu_F),
            "mu_CR": float(mu_CR),
            "len_S_F": int(len_S_F),
            "diversity": float(diversity),
            "stag_counter": int(stag_counter),
            "NP": int(NP),
            "p": float(p),
            "sigma_noise": float(sigma_noise)
        })
