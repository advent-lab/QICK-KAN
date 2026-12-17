#!/bin/bash
# Data-free check of the shipped designs: no GPU, no dataset, no Vivado.
# usage: check_designs.sh [DESIGN_DIR ...]     (default: every design in designs/)
# For each design:
#   1. tools/tree_golden.py --check   the bit-exact integer model, rebuilt from the tree's own files
#                                     (.mem weights, manifest constants, KAN truth tables), reproduces
#                                     the shipped golden vectors
#   2. rtl/sim/run_ghdl_kan.sh        GHDL: the KAN core matches the golden vectors, at its exact latency
#   3. rtl/sim/test_mq_tree_pyverilator.py   Verilator: every matched filter, the whole chain and both
#                                     window-gated integration tops match the golden decisions
#                                     (gapless, gapped, skewed streams, trace framings, negative controls)
set -o pipefail; source "$(dirname "$0")/env.sh"
cd "$QK_ROOT"
[ $# -gt 0 ] && TREES=("$@") || TREES=(designs/*/)
LOG=${QK_RUN_ROOT}/check_designs; mkdir -p "$LOG"
pass=0; fail=()
for t in "${TREES[@]}"; do
  t=$(realpath "$t"); n=$(basename "$t")
  ok=1
  $PY tools/tree_golden.py "$t" --check > "$LOG/$n.model.log" 2>&1 || ok=0
  bash rtl/sim/run_ghdl_kan.sh "$t" > "$LOG/$n.ghdl.log" 2>&1 || ok=0
  grep -q "PASS: GHDL KAN core simulation matches golden vectors" "$LOG/$n.ghdl.log" || ok=0
  (cd rtl/sim && $HDL_PY test_mq_tree_pyverilator.py "$t") > "$LOG/$n.ladder.log" 2>&1 || ok=0
  grep -q "ALL PASS" "$LOG/$n.ladder.log" || ok=0
  if [ $ok = 1 ]; then pass=$((pass+1)); echo "PASS $n"
  else fail+=("$n"); echo "FAIL $n (logs: $LOG/$n.*.log)"; fi
done
echo "${pass}/${#TREES[@]} designs pass"
[ ${#fail[@]} -eq 0 ]
