"""Run manifests, checkpointing, and dataset splitting for DE search."""

import os
import json
import time
import pickle
import random
import hashlib
import subprocess
import datetime

import numpy as np

import qk_config

DEFAULT_RUN_ROOT = os.path.join(qk_config.RUN_ROOT, "searches")


def _utcnow():
    return datetime.datetime.utcnow().isoformat() + "Z"


def git_sha(repo_dir=None):
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True,
            cwd=repo_dir or os.path.dirname(os.path.abspath(__file__)), timeout=10,
        ).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def make_run_dir(exp_id, run_root=DEFAULT_RUN_ROOT, resume_dir=None):
    """Create (or reuse, when resuming) the run directory."""
    if resume_dir:
        if not os.path.isdir(resume_dir):
            raise FileNotFoundError(f"--resume dir not found: {resume_dir}")
        return resume_dir
    run_dir = os.path.join(run_root, exp_id,
                           datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(run_dir, exist_ok=True)
    return run_dir


def write_manifest(run_dir, config: dict, data_paths: list):
    manifest = {
        "created_utc": _utcnow(),
        "git_sha": git_sha(),
        "config": config,
        "data": [os.path.abspath(p) for p in data_paths],
        "hostname": os.uname().nodename,
        "cwd": os.getcwd(),
    }
    with open(os.path.join(run_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, default=str)
    return manifest


# -----------------------
# Checkpointing
# -----------------------
CKPT_NAME = "checkpoint.pkl"


def save_checkpoint(run_dir, state: dict):
    """Atomic checkpoint: write tmp then rename. Captures RNG states so a
    resumed run continues the same stochastic trajectory."""
    state = dict(state)
    state["_rng_python"] = random.getstate()
    state["_rng_numpy"] = np.random.get_state()
    state["_saved_utc"] = _utcnow()
    tmp = os.path.join(run_dir, CKPT_NAME + ".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(state, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, os.path.join(run_dir, CKPT_NAME))


def load_checkpoint(run_dir):
    path = os.path.join(run_dir, CKPT_NAME)
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        state = pickle.load(f)
    random.setstate(state.pop("_rng_python"))
    np.random.set_state(state.pop("_rng_numpy"))
    print(f"[RESUME] Loaded checkpoint from {path} "
          f"(gen {state.get('gen')}, saved {state.get('_saved_utc')})")
    return state


# -----------------------
# Splits
# -----------------------
def train_val_indices(n, val_frac=0.15, seed=1234):
    """Deterministic shuffled split of [0, n). DE fitness uses val; the test
    set stays untouched until final retrains."""
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    n_val = int(round(n * val_frac))
    val_idx = np.sort(perm[:n_val])
    fit_idx = np.sort(perm[n_val:])
    return fit_idx, val_idx


def subsample_indices(idx, max_n, seed=1234):
    """Deterministic random subsample of an index array (reduced DE budget)."""
    if max_n is None or max_n <= 0 or len(idx) <= max_n:
        return idx
    rng = np.random.default_rng(seed)
    return np.sort(rng.choice(idx, size=max_n, replace=False))

