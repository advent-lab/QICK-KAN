# KANELE (vendored)

Unmodified copy of the KANELE modules this flow needs, from
https://github.com/Duchstf/KANELE at commit `9b9621f15e5a2a2a2e688e2060fcb8b75e548e8f`:

* `src/KANQuant.py` — quantized KAN layers (Brevitas)
* `src/quant.py` — Brevitas activation wrappers (Apache-2.0 header, derived from Xilinx LogicNets / NeuraLUT)
* `src/KAN_LUT.py` — truth-table extraction and VHDL firmware generation
* `src/templates/` — VHDL / Tcl templates used by `KAN_LUT.py`
* `src/__init__.py`

KANELÉ: Kolmogorov–Arnold Networks for Efficient LUT-based Evaluation —
D. Hoang, A. Gupta, P. Harris, FPGA '26 (https://doi.org/10.1145/3748173.3779202,
https://arxiv.org/abs/2512.12850). License: MIT, see `LICENSE`.

This directory may later be replaced by a git submodule of the upstream repository.
