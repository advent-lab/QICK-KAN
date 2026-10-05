#!/bin/bash
# Test-split evaluation of the five seed retrains of one design.
# usage: evaluate.sh TRACK SEED [W [genes]]
#   -> $QK_RUN_ROOT/ckpt/<EXP>/winner_s*_test.json + test_summary.json (mean ± sd over seeds)
#   W: the window-study design re-searched at W; "W genes": the W = 500 design's genes retrained at W.
set -e; source "$(dirname "$0")/env.sh"
track_env "$1" "$2" "$3"
D=$EXP; [ "$4" = genes ] && D=${BASE}_genes_w$W
for v in DE_MQ_LAYOUT DE_MQ_DEMOD_CACHE DE_MQ_LABEL_CACHE DE_MQ_WINDOW_END; do unset $v; done   # taken from each checkpoint
cd "$QK_ROOT"; $PY tools/eval_seeds.py "$QK_RUN_ROOT/ckpt/$D" --device cpu
