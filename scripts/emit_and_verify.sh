#!/bin/bash
# RTL for one checkpoint. usage: emit_and_verify.sh CKPT OUT_TREE [--sim] [emitter options]
#   rtl/emit_mq_design.py   emits the tree, scores it on the validation split, and writes prediction.json
#                           (the cost model's area / period / cycles for the built design)
#   --sim                   also simulate the RTL against the golden vectors (paper Section 3.5, steps 3-4):
#                           rtl/sim/run_ghdl_kan.sh (GHDL: KAN core function + exact latency) and
#                           rtl/sim/test_mq_tree_pyverilator.py (Verilator: filters, chain, both window-gated tops)
#   (--trace_len N sets the gated tops' TRACE_LEN; --verify_split test checks on test shots instead)
set -eo pipefail; source "$(dirname "$0")/env.sh"
CKPT=$(realpath "$1"); TREE=$(realpath -m "$2"); shift 2
SIM=0; ARGS=(); for a in "$@"; do [ "$a" = --sim ] && SIM=1 || ARGS+=("$a"); done
mkdir -p "$(dirname "$TREE")"; cd "$QK_ROOT"
CUDA_VISIBLE_DEVICES= $PY rtl/emit_mq_design.py --ckpt "$CKPT" --out "$TREE" --verify_split val "${ARGS[@]}" 2>&1 | tee "$TREE.emit.log"
if [ $SIM = 1 ]; then
  bash rtl/sim/run_ghdl_kan.sh "$TREE" 2>&1 | tee "$TREE.ghdl.log"
  (cd rtl/sim && $HDL_PY test_mq_tree_pyverilator.py "$TREE") 2>&1 | tee "$TREE.ladder.log"
  grep -q "^ALL PASS" "$TREE.ladder.log"
  echo "emitted and simulated: $TREE"
else
  echo "emitted: $TREE"
fi
