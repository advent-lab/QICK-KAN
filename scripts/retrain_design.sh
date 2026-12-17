#!/bin/bash
# Reproduce one shipped design without the search: retrain its design vector with five seeds, score the
# seeds on the test split, then emit and verify the RTL of the seed-777 model.
# usage: retrain_design.sh NAME [W]    NAME = a folder of designs/ (it holds design.json)
#   W: retrain the same design at a shorter acquisition window ending at sample W (the paper's
#      shorter-window experiment: same architecture, template and fold re-derived, KAN retrained)
#   -> $QK_RUN_ROOT/ckpt/NAME[_wW]/  winner_s777..781.pt, test_summary.json (mean ± sd over seeds)
#   -> $QK_RUN_ROOT/rtl/NAME[_wW]/   the emitted tree, after the gates of emit_and_verify.sh
# Needs the dataset cache of the design's track (README, Data). QK_DEVICES picks the GPUs (or cpu).
set -e; source "$(dirname "$0")/env.sh"
[ -n "$1" ] || { echo "usage: retrain_design.sh NAME [W]   (NAME in designs/)"; exit 2; }
D="$QK_ROOT/designs/$1/design.json"; test -f "$D" || { echo "no $D"; exit 2; }
read -r TRACK W VEC < <($PY -c "
import json; d = json.load(open('$D')); print(d['track'], d['window_end'], json.dumps(d['vector'], separators=(',', ':')))")
TAG=$1; [ -n "$2" ] && { W=$2; TAG=$1_w$2; }
track_env "$TRACK" 777 "$W"
OUT="$QK_RUN_ROOT/ckpt/$TAG"
train5 "$VEC" "$OUT"
for v in DE_MQ_LAYOUT DE_MQ_DEMOD_CACHE DE_MQ_LABEL_CACHE DE_MQ_WINDOW_END; do unset $v; done   # taken from each checkpoint
cd "$QK_ROOT"; $PY tools/eval_seeds.py "$OUT" --device cpu
bash "$QK_ROOT/scripts/emit_and_verify.sh" "$OUT/winner_s777.pt" "$QK_RUN_ROOT/rtl/$TAG"
