#!/bin/bash
# Stage 1: one DE search with the production recipe. usage: search.sh TRACK SEED JOBS [W]
#   TRACK = fermilab | lienhard | lienhard_q1..lienhard_q5; JOBS = parallel evaluations;
#   W = window end in samples (default 500; other values = the window study, runs get the suffix _w<W>)
set -e; source "$(dirname "$0")/env.sh"
track_env "$1" "$2" "$4"
cd "$QK_ROOT"
KANELE_BATCH=8192 KANELE_LR=0.004 KANELE_GPU_LOOP=1 \
  $PY de_kanele_multiqubit.py --exp_id $EXP --run_root "$QK_RUN_ROOT/searches" --devices "$DEVICES" \
  --popsize 40 --gens 40 --jobs $3 --seed $2 --weights 0.8,0.1,0.1 --de_epochs 12 \
  --train_subsample 150000 --window_end $W \
  --demod_cache "$DE_MQ_DEMOD_CACHE" --label_cache "$DE_MQ_LABEL_CACHE" $EXTRA
R=$(run_dir_of); test -f "$R/best_config.json"
if [ "$QK_NO_RMF" = 1 ]; then
  $PY -c "import json,sys; m=json.load(open('$R/manifest.json')); sys.exit(0 if m['config'].get('no_rmf') is True else 1)"
fi
echo "search done: $R"
