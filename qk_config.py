"""Filesystem paths and configuration for datasets and run artifacts."""

import os
import glob

REPO = os.path.dirname(os.path.abspath(__file__))


def _env_path(name, default):
    return os.path.abspath(os.path.expanduser(os.environ.get(name, default)))


DATA_ROOT = _env_path("QK_DATA_ROOT", os.path.join(REPO, "data"))
RUN_ROOT = _env_path("QK_RUN_ROOT", os.path.join(REPO, "runs"))
LIENHARD_CACHE = _env_path("QK_LIENHARD_CACHE", os.path.join(DATA_ROOT, "lienhard"))
FERMILAB_CACHE = _env_path("QK_FERMILAB_CACHE", os.path.join(DATA_ROOT, "fermilab"))
KANELE_SRC = _env_path("KANELE_SRC", os.path.join(REPO, "third_party", "kanele", "src"))
TRACE_SAMPLES = {"fermilab": 750, "lienhard": 500}


def dataset_of(cache):
    """'fermilab' or 'lienhard': by trace length if the cache is present, else by its name."""
    x = sorted(glob.glob(os.path.join(str(cache), "X_test_q*.npy")))
    if x:
        import numpy as np
        return "fermilab" if np.load(x[0], mmap_mode="r").shape[1] == TRACE_SAMPLES["fermilab"] else "lienhard"
    return "fermilab" if "fermilab" in str(cache).lower() else "lienhard"


def resolve_cache(recorded):
    """The recorded cache if present, else this machine's cache of the same dataset."""
    if recorded and os.path.exists(recorded):
        return recorded
    name = dataset_of(recorded)
    local = FERMILAB_CACHE if name == "fermilab" else LIENHARD_CACHE
    if dataset_of(local) != name:
        raise SystemExit(f"{local} is not a {name} cache (needed for {recorded})")
    return local
