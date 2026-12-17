#!/usr/bin/env python3
"""Five-qubit fidelity of per-qubit designs (the paper's MIT Single Qubit row).

  python tools/combine_per_qubit.py CKPT_DIR_Q1 ... CKPT_DIR_Q5

Each CKPT_DIR holds the test_summary.json of one per-qubit design (tools/eval_seeds.py).
Prints each qubit's mean test fidelity over seeds, their geometric mean F5Q, and F4Q (without Q2).
"""

import json
import os
import sys

import numpy as np

if len(sys.argv) < 2:
    sys.exit(__doc__)
F = {}
for d in sys.argv[1:]:
    s = json.load(open(os.path.join(d, "test_summary.json")))
    (q, f), = s["per_qubit_mean"].items()
    F[int(q)] = f
for q in sorted(F):
    print(f"Q{q}  {F[q]:.4f}")
print(f"F{len(F)}Q {np.prod(list(F.values())) ** (1 / len(F)):.4f}")
if sorted(F) == [1, 2, 3, 4, 5]:
    rest = [F[q] for q in (1, 3, 4, 5)]
    print(f"F4Q {np.prod(rest) ** 0.25:.4f}  (without Q2)")
