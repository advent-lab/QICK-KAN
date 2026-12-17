#!/bin/bash
# Stage 2: top-10 distinct designs of the final population retrained at full budget.
# usage: stage2.sh TRACK SEED [JOBS] [W]
set -e; source "$(dirname "$0")/env.sh"
track_env "$1" "$2" "$4"
R=$(run_dir_of)
SMOKE=(); [ -n "$QK_STAGE2_SMOKE_EPOCHS" ] && SMOKE=(--smoke_epochs $QK_STAGE2_SMOKE_EPOCHS --smoke_subsample ${QK_STAGE2_SMOKE_SUBSAMPLE:-20000})
cd "$QK_ROOT"; $PY tools/stage2_reeval.py "$R" --k ${QK_STAGE2_K:-10} --jobs ${3:-10} --devices "$DEVICES" "${SMOKE[@]}"
echo "stage 2 done: $R"
