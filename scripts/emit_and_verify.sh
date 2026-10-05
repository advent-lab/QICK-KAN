#!/bin/bash
# RTL for one checkpoint + the three gates. usage: emit_and_verify.sh CKPT OUT_TREE [emitter options]
#   1. rtl/emit_mq_design.py       (CPU; bit-exactness checks inside, on the validation split unless
#                                   --verify_split test is given; --trace_len N sets the gated tops' TRACE_LEN)
#   2. rtl/sim/run_ghdl_kan.sh     (GHDL: KAN core function + exact streaming latency)
#   3. tools/price_tree.py         (search fold == emitted fold, priced == built)
#   4. rtl/sim/test_mq_tree_pyverilator.py (L2 stream ladder incl. the window-gated tops; $QK_HDL_PYTHON)
set -eo pipefail; source "$(dirname "$0")/env.sh"
CKPT=$(realpath "$1"); TREE=$(realpath -m "$2"); shift 2
mkdir -p "$(dirname "$TREE")"; cd "$QK_ROOT"
CUDA_VISIBLE_DEVICES= $PY rtl/emit_mq_design.py --ckpt "$CKPT" --out "$TREE" --verify_split val "$@" 2>&1 | tee "$TREE.emit.log"
bash rtl/sim/run_ghdl_kan.sh "$TREE" 2>&1 | tee "$TREE.ghdl.log"
CUDA_VISIBLE_DEVICES= $PY tools/price_tree.py "$TREE" --json "$TREE.pred.json" 2>&1 | tee "$TREE.price.log"
(cd rtl/sim && $HDL_PY test_mq_tree_pyverilator.py "$TREE") 2>&1 | tee "$TREE.ladder.log"
echo "all gates passed: $TREE"
