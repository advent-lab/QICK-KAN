# Shared settings of the production recipe; sourced by the other scripts.
# Override any of these in the environment before calling a script:
#   QK_PYTHON        python of the training environment     (default: python)
#   QK_HDL_PYTHON    python with pyverilator + verilator     (default: $QK_PYTHON)
#   GHDL             GHDL binary                             (default: ghdl)
#   QK_DATA_ROOT, QK_RUN_ROOT, QK_LIENHARD_CACHE, QK_FERMILAB_CACHE  (see qk_config.py)
#   QK_DEVICES       comma-separated GPU ids, or "cpu"       (default: 0)
#   QK_NO_RMF        1 (default) = no RMF option in the search space, as for the current designs;
#                    0 = put the RMF option back (runs get the suffix _rmf)
#   Targets and budget (defaults = the paper's; configs/*.env set them per experiment):
#   QK_PART, QK_CLOCK_NS, QK_AREA_NORM, QK_LATENCY_TARGET_NS, QK_MAX_LUT, QK_COST_FIT (read by kanele_core.py),
#   QK_WEIGHTS (fidelity,area,latency), QK_POP, QK_GENS, QK_DE_EPOCHS, QK_DE_SUBSAMPLE (search),
#   QK_STAGE2_K (finalists retrained at full budget), QK_EPOCHS, QK_TRAIN_SUBSAMPLE, QK_SEEDS (final retrains)
QK_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
PY=${QK_PYTHON:-python}
HDL_PY=${QK_HDL_PYTHON:-$PY}
export GHDL=${GHDL:-ghdl}
export QK_DATA_ROOT=${QK_DATA_ROOT:-$QK_ROOT/data}
export QK_RUN_ROOT=${QK_RUN_ROOT:-$QK_ROOT/runs}
LIENHARD=${QK_LIENHARD_CACHE:-$QK_DATA_ROOT/lienhard}
FERMILAB=${QK_FERMILAB_CACHE:-$QK_DATA_ROOT/fermilab}
DEVICES=${QK_DEVICES:-0}
IFS=, read -r -a DEVICE_LIST <<< "$DEVICES"
export KANELE_NO_GPU_CLEANUP=1 DE_MQ_COST_MODEL=measured
unset KANELE_BATCH KANELE_LR KANELE_GPU_LOOP
QK_NO_RMF=${QK_NO_RMF:-1}
if [ "$QK_NO_RMF" = 1 ]; then export DE_MQ_NO_RMF=1; SFX=""; else unset DE_MQ_NO_RMF; SFX=_rmf; fi

# $1 = fermilab | lienhard | lienhard_q1..lienhard_q5 | custom ; $2 = seed ; $3 = window end W (samples, default 500)
#   custom: any dataset cache with the same layout; set QK_CACHE (cache dir), QK_LAYOUT (qubits, e.g. "1" or
#   "3 2 1"), QK_TS_NS (ns per sample, default 2.0) and optionally QK_NAME (run name, default custom)
#   -> exports layout / caches / DE_MQ_WINDOW_END, sets EXP (suffix _w<W> unless W = 500), BASE (EXP at W = 500),
#      W and EXTRA
track_env() {
  W=${3:-500}; export DE_MQ_WINDOW_END=$W
  case "$1" in
    fermilab) export DE_MQ_LAYOUT="1" DE_MQ_DEMOD_CACHE=$FERMILAB DE_MQ_LABEL_CACHE=$FERMILAB
              EXP=fermilab_s$2$SFX; EXTRA="--ts_ns 3.255" ;;
    lienhard) export DE_MQ_LAYOUT="5 4 3 2 1" DE_MQ_DEMOD_CACHE=$LIENHARD DE_MQ_LABEL_CACHE=$LIENHARD
              EXP=lienhard_s$2$SFX; EXTRA="" ;;
    lienhard_q[1-5]) export DE_MQ_LAYOUT="${1#lienhard_q}" DE_MQ_DEMOD_CACHE=$LIENHARD DE_MQ_LABEL_CACHE=$LIENHARD
              EXP=lienhard_q${1#lienhard_q}_s$2$SFX; EXTRA="" ;;
    custom) [ -n "$QK_CACHE" ] && [ -n "$QK_LAYOUT" ] || { echo "custom track needs QK_CACHE and QK_LAYOUT"; exit 2; }
              export DE_MQ_LAYOUT="$QK_LAYOUT" DE_MQ_DEMOD_CACHE=$(realpath "$QK_CACHE") DE_MQ_LABEL_CACHE=$(realpath "$QK_CACHE")
              EXP=${QK_NAME:-custom}_s$2$SFX; EXTRA="--ts_ns ${QK_TS_NS:-2.0}" ;;
    *) echo "unknown track $1 (fermilab | lienhard | lienhard_q1..lienhard_q5 | custom)"; exit 2 ;;
  esac
  BASE=$EXP; [ "$W" != 500 ] && EXP=${EXP}_w$W
  return 0
}
run_dir_of() { ls -d "$QK_RUN_ROOT"/searches/$EXP/*/ 2>/dev/null | tail -1; }

# Five full-budget retrains (seeds $QK_SEEDS, default 777-781; $QK_EPOCHS, default 25 epochs; validation only)
# of one gene vector.
# $1 = vector (JSON), $2 = output dir. Seeds go round-robin over QK_DEVICES; QK_DEVICES=cpu trains on CPU.
train5() {
  local VEC=$1 OUT=$2 pids=() i=0 s VIS rc=0
  mkdir -p "$OUT"; echo "$VEC" > "$OUT/winner_vector.json"
  cd "$QK_ROOT"
  for s in ${QK_SEEDS:-777 778 779 780 781}; do
    if [ "$DEVICES" = cpu ]; then DEV=(--device cpu); VIS=""
    else VIS=${DEVICE_LIST[$(( i % ${#DEVICE_LIST[@]} ))]}; DEV=(--device cuda); fi
    i=$((i+1))
    KANELE_EVAL_CHUNK=1024 CUDA_VISIBLE_DEVICES=$VIS $PY tools/train_ckpt.py --vec "$VEC" "${DEV[@]}" --epochs ${QK_EPOCHS:-25} --subsample ${QK_TRAIN_SUBSAMPLE:-0} \
      --seed $s --out "$OUT/winner_s$s.pt" > "$OUT/winner_s$s.log" 2>&1 & pids+=($!)
  done
  for p in "${pids[@]}"; do wait $p || rc=1; done
  return $rc
}
