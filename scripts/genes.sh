#!/bin/bash
# Window study, "genes" arm: the W = 500 design's genes (its retrained stage-2 winner, unchanged) retrained at
# window end W with five seeds. Needs retrain.sh TRACK SEED first.
# usage: genes.sh TRACK SEED W       -> $QK_RUN_ROOT/ckpt/<BASE>_genes_w<W>/winner_s<seed>.pt
# (The other arm, a full re-search at W, is search.sh / stage2.sh / retrain.sh with the extra argument W.)
set -e; source "$(dirname "$0")/env.sh"
[ -n "$3" ] || { echo "usage: genes.sh TRACK SEED W"; exit 2; }
track_env "$1" "$2" "$3"
SRC="$QK_RUN_ROOT/ckpt/$BASE/winner_vector.json"; test -f "$SRC" || { echo "no $SRC (run retrain.sh $1 $2 first)"; exit 2; }
train5 "$(cat "$SRC")" "$QK_RUN_ROOT/ckpt/${BASE}_genes_w$W"
