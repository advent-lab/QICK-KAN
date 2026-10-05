#!/usr/bin/env bash
# GHDL simulation of emitted KANELE KAN core against golden simulation vectors.
# Usage: ./run_ghdl_kan.sh TREE
set -euo pipefail

GHDL=${GHDL:-ghdl}
HERE=$(cd "$(dirname "$0")" && pwd)
[ $# -ge 1 ] || { echo "usage: $0 TREE"; exit 2; }
DESIGN=$(realpath "$1")
FW="$DESIGN/kan/firmware"
MAN="$DESIGN/manifest.json"
PY=${PYTHON:-python3}
jget() { "$PY" -c "import json,sys; d=json.load(open('$MAN')); print(eval(sys.argv[1]))" "$1"; }

LAT=$(jget "d['kan_latency_cycles']")

WORK=$(mktemp -d "${TMPDIR:-/tmp}/ghdl_kan.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"

# LUT MEMFILE generics and the tb's vectors are cwd-relative
cp "$FW"/mem/*.mem .
cp "$FW"/sim/vectors_in.txt "$FW"/sim/vectors_out.txt .

# Local patch for GHDL strictness: KANELE's saturate() uses an aggregate
# with a non-locally-static choice next to 'others' ((W-1 => '0',
# others => '1')), which the LRM forbids though Vivado accepts it. Rewrite
# the constants as variables assigned after 'begin'. Simulation-only copy;
# the shipped firmware stays as KANELE generates it.
patch_pkg() {
cp "$1" PkgKAN_patched.vhd
"$PY" - <<'PYEOF'
import re
s = open("PkgKAN_patched.vhd").read()
s = s.replace(
    "constant MAX_W_BITS : signed(W-1 downto 0) := (W-1 => '0', others => '1');",
    "variable MAX_W_BITS : signed(W-1 downto 0) := (others => '1');")
s = s.replace(
    "constant MIN_W_BITS : signed(W-1 downto 0) := (W-1 => '1', others => '0');",
    "variable MIN_W_BITS : signed(W-1 downto 0) := (others => '0');")
s = re.sub(r"variable max_for_comp : signed\(x'length-1 downto 0\) := resize\(MAX_W_BITS, x'length\);",
           "variable max_for_comp : signed(x'length-1 downto 0);", s)
s = re.sub(r"variable min_for_comp : signed\(x'length-1 downto 0\) := resize\(MIN_W_BITS, x'length\);",
           "variable min_for_comp : signed(x'length-1 downto 0);", s)
s, n = re.subn(r"(variable result : signed\(W-1 downto 0\);\s*\n\s*begin)",
               r"""\1
      MAX_W_BITS(W-1) := '0';
      MIN_W_BITS(W-1) := '1';
      max_for_comp := resize(MAX_W_BITS, x'length);
      min_for_comp := resize(MIN_W_BITS, x'length);""", s, count=1)
assert n == 1, "saturate() body anchor not found"
open("PkgKAN_patched.vhd", "w").write(s)
PYEOF
}
patch_pkg "$FW/src/PkgKAN.vhd"

STD=(--std=08 -frelaxed-rules)
"$GHDL" -a "${STD[@]}" --work=xpm "$HERE/xpm_vcomponents_stub.vhd" \
                                   "$HERE/xpm_memory_sprom_stub.vhd"
"$GHDL" -a "${STD[@]}" -P. --work=work \
    "$FW/src/PkgLUT.vhd" PkgKAN_patched.vhd \
    "$FW"/src/LUT_*.vhd "$FW/src/KAN.vhd" "$FW/sim/tb_kan.vhd" "$HERE/tb_kan_stream.vhd"
"$GHDL" -e "${STD[@]}" -P. tb_kan
"$GHDL" -e "${STD[@]}" -P. tb_kan_stream

# --stop-time bounds the run: the tb's free-running clock otherwise keeps
# the simulator alive after the final 'wait'.
"$GHDL" -r "${STD[@]}" -P. tb_kan --ieee-asserts=disable --stop-time=200us 2>&1 \
    | tee ghdl_run.log | grep -E "PASSED|FAILED|Mismatch" | tail -5
grep -q "ALL TESTS PASSED" ghdl_run.log \
    && echo "PASS: GHDL KAN core simulation matches golden vectors" \
    || { echo "FAIL: see ghdl log"; cp ghdl_run.log "$DESIGN/ghdl_kan_fail.log"; exit 1; }

"$GHDL" -r "${STD[@]}" -P. tb_kan_stream -gLATENCY="$LAT" --ieee-asserts=disable \
    --stop-time=200us 2>&1 | tee ghdl_stream.log | grep -E "stream:|PASSED|FAILED|Mismatch" | tail -6
grep -q "STREAM TEST PASSED" ghdl_stream.log \
    && echo "PASS: GHDL KAN core streaming 1 vector/cycle at exact latency $LAT" \
    || { echo "FAIL: streaming/latency test"; cp ghdl_stream.log "$DESIGN/ghdl_kan_stream_fail.log"; exit 1; }
