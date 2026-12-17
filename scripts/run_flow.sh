#!/bin/bash
# The whole QICK-KAN flow for one experiment, from a config file:
#   search -> stage 2 (full-budget re-rank) -> five-seed retrain -> test -> RTL + gates -> Vivado bundle
# usage: run_flow.sh CONFIG [--smoke] [--sim] [--vivado]
#   CONFIG    configs/mit_joint.env | mit_per_qubit.env | fermilab_single_qubit.env | your copy of custom.env
#             (dataset, qubit layout, window, FPGA part, clock, area/latency targets, objective weights, budget)
#   --smoke   tiny budget (about 8 minutes on CPU): checks that every stage runs; its numbers mean nothing
#   --sim     also simulate the emitted RTL bit-exactly (GHDL + Verilator; needs the qick-kan-sim environment)
#   --vivado  also run Vivado (on PATH) on the bundle and compare the result with the prediction
# Outputs under $QK_RUN_ROOT (default runs/): searches/, ckpt/<EXP>/test_summary.json, rtl/<EXP>/,
# vivado/<experiment>/ (bundle, PREDICTIONS.csv), and a summary at the end.
set -e
[ -f "$1" ] || { echo "usage: run_flow.sh CONFIG [--smoke] [--sim] [--vivado]"; exit 2; }
CONFIG=$(realpath "$1"); shift
SMOKE=0; VIVADO=0; SIM=()
for a in "$@"; do case "$a" in --smoke) SMOKE=1 ;; --vivado) VIVADO=1 ;; --sim) SIM=(--sim) ;; *) echo "unknown option $a"; exit 2 ;; esac; done
set -a; source "$CONFIG"; set +a
if [ $SMOKE = 1 ]; then
  export QK_POP=4 QK_GENS=1 QK_DE_EPOCHS=1 QK_DE_SUBSAMPLE=4000 QK_STAGE2_K=2 QK_JOBS=2 \
         QK_STAGE2_SMOKE_EPOCHS=1 QK_STAGE2_SMOKE_SUBSAMPLE=4000 QK_EPOCHS=1 QK_TRAIN_SUBSAMPLE=4000 \
         QK_SEEDS="777 778" QK_EXPERIMENT=${QK_EXPERIMENT}_smoke
  export QK_RUN_ROOT=$(realpath -m "${QK_RUN_ROOT:-$(dirname "$0")/../runs}")/smoke
fi
source "$(dirname "$0")/env.sh"
S=$QK_ROOT/scripts; SEED=${QK_SEARCH_SEED:-777}; W=${QK_WINDOW_END:-500}
FIRST=$(echo $QK_SEEDS | awk '{print $1}'); FIRST=${FIRST:-777}
echo "[flow] $QK_EXPERIMENT: tracks $QK_TRACKS, window end $W, part $QK_PART, clock $QK_CLOCK_NS ns," \
     "T* $QK_LATENCY_TARGET_NS ns, area norm $QK_AREA_NORM, weights $QK_WEIGHTS$([ $SMOKE = 1 ] && echo ', SMOKE')"
TREES=(); CKPTS=(); NAMES=()
for T in $QK_TRACKS; do
  bash $S/search.sh "$T" $SEED ${QK_JOBS:-12} $W
  bash $S/stage2.sh "$T" $SEED ${QK_JOBS:-12} $W
  bash $S/retrain.sh "$T" $SEED $W
  bash $S/evaluate.sh "$T" $SEED $W
  track_env "$T" $SEED $W
  bash $S/emit_and_verify.sh "$QK_RUN_ROOT/ckpt/$EXP/winner_s$FIRST.pt" "$QK_RUN_ROOT/rtl/$EXP" "${SIM[@]}"
  TREES+=("$QK_RUN_ROOT/rtl/$EXP"); CKPTS+=("$QK_RUN_ROOT/ckpt/$EXP"); NAMES+=("$EXP")
done
OUT=$QK_RUN_ROOT/vivado/$QK_EXPERIMENT
cd "$QK_ROOT"
$PY vivado/build_bundle.py "${TREES[@]}" --names "${NAMES[@]}" --out "$OUT" --no_tar \
    --part "$QK_PART" --clock ${QK_OOC_CONSTRAINT_NS:-3.0} --hdl_python "$HDL_PY" --ghdl "$GHDL" "${SIM[@]}"
if [ $VIVADO = 1 ]; then
  $PY vivado/run_campaign.py --root "$OUT" --jobs ${#TREES[@]}
  $PY tools/compare_predictions.py "$OUT" || true
fi
echo; echo "[flow] $QK_EXPERIMENT done"
for i in "${!NAMES[@]}"; do
  $PY -c "
import json; s = json.load(open('${CKPTS[$i]}/test_summary.json')); m = json.load(open('${TREES[$i]}/manifest.json'))
print(f\"  ${NAMES[$i]}: test F {s['test_F_mean']:.4f} +- {s['test_F_sd']:.5f} over {s['n_seeds']} seeds; \"
      f\"KAN {'-'.join(map(str, m['kan_layers']))}; {m['decision_latency_cycles']['mq_folded']} cycles\")"
done
[ ${#CKPTS[@]} -gt 1 ] && $PY tools/combine_per_qubit.py "${CKPTS[@]}"
echo "  predictions: $OUT/PREDICTIONS.csv$([ $VIVADO = 1 ] && echo "; post-route: $OUT/CHAINS/*/post_impl_*.rpt")"
