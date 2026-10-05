#!/bin/bash
# Stage 2: top-10 distinct designs of the final population retrained at full budget.
# usage: stage2.sh TRACK SEED [JOBS] [W]
set -e; source "$(dirname "$0")/env.sh"
track_env "$1" "$2" "$4"
R=$(run_dir_of); test -f "$R/best_config.json"
cd "$QK_ROOT"; $PY tools/stage2_reeval.py "$R" --k 10 --jobs ${3:-10} --devices "$DEVICES"
test -f "$R/stage2.json"; echo "stage 2 done: $R/stage2.json"
