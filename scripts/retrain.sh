#!/bin/bash
# Five-seed full-budget retrains (seeds 777-781, validation only) of a search's stage-2 winner.
# usage: retrain.sh TRACK SEED [W]   -> $QK_RUN_ROOT/ckpt/<EXP>/winner_s<seed>.pt (+ _eval.json, .log)
# Seeds are spread round-robin over QK_DEVICES (one process per seed); QK_DEVICES=cpu trains on CPU.
set -e; source "$(dirname "$0")/env.sh"
track_env "$1" "$2" "$3"
R=$(run_dir_of); VEC=$($PY -c "import json; print(json.dumps(json.load(open('$R/stage2.json'))['winner']['vector']))")
train5 "$VEC" "$QK_RUN_ROOT/ckpt/$EXP"
