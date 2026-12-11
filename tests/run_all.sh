#!/usr/bin/env bash
# All inputs and OUT must be absolute. Start in the Saturn repository.
set -euo pipefail
: "${OUT:?new log directory}" "${STOCK:?stock checkout}" "${CONVERTER:?ICC converter}" "${MAIN:?Main reference}"
mkdir "$OUT"
export PYTHONPATH="$PWD/tests:$CONVERTER:${PYTHONPATH:-}" PYTHONDONTWRITEBYTECODE=1
mcl="$CONVERTER/docs/component17/monitor3.mcl"
test -z "${PROFILE:-}" || test -f "$PROFILE"
extra=()
if [[ -n "${PROFILE:-}" ]]; then extra=(--profile "$PROFILE"); fi
run() {
    local log="$OUT/$1.log"
    shift
    printf '%q ' "$@" >>"$OUT/commands"
    printf '\n' >>"$OUT/commands"
    "$@" >"$log" 2>&1 || { tail -n 25 "$log"; return 1; }
    echo "PASS $(basename "$log")"
}
git rev-parse HEAD >"$OUT/revision"
git status --short >"$OUT/status"
run omitted python3 tests/stock_equivalence.py
run waveform python3 tests/stock_waveforms.py "$STOCK"
run variants python3 tests/variants.py "$STOCK"
run diagnostics python3 tests/compare_elaboration.py "$STOCK" "$OUT/slang"
run loader python3 tests/loader.py "$MAIN" "${PROFILE:-$mcl}"
run native c++ -std=c++14 -Wall -Wextra -Werror "$MAIN/component_file.cpp" "$MAIN/tests/component/component_trace.cpp" -o "$OUT/trace"
run traffic "$OUT/trace" "${PROFILE:-$mcl}"
run shared python3 tests/run_bus.py "$OUT/traffic.log" "${PROFILE:-$mcl}"
run empty-build iverilog -g2012 -s empty_select_tb -o "$OUT/empty" tests/empty_select_tb.sv rtl/hps_ext.v
run empty vvp "$OUT/empty"
run startup-build iverilog -g2012 -s component_startup_tb -o "$OUT/start" sys/component_{video,lut}.sv sys/vga_out.sv tests/component_startup_tb.sv
run startup vvp "$OUT/start"
run banks python3 tests/run_banks.py
run lint verilator --lint-only -Wall -Wno-fatal -DMISTER_COMPONENT_M10K --top-module component_resource tests/altsyncram_model.sv sys/component_{lut,upload,video}.sv sys/vga_out.sv tests/component_resource.sv
run ce-build ghdl -a --std=08 --workdir="$OUT" rtl/CEGen.vhd tests/saturn_ce.vhd
run ce ghdl -r --std=08 --workdir="$OUT" saturn_ce
run cdd-build verilator --binary --timing -CFLAGS -std=c++20 -Wno-fatal --top-module bridge_tb --Mdir "$OUT/cdd" tests/bridge_tb.sv rtl/hps_ext.v rtl/hps2cdd.sv
run cdd "$OUT/cdd/Vbridge_tb"
run pads python3 tests/peripherals.py
run raster python3 tests/run_saturn_video.py
run proof sby -f -d "$OUT/uploader" tests/upload.sby
run formal python3 tests/prove.py "$OUT/formal"
run encoder yosys -p 'read_verilog -sv sys/vga_out.sv; synth_intel_alm -top vga_out -noiopad -noclkbuf; stat'
run mapped yosys -s tests/resource.ys -b json -o "$OUT/primitive.json"
run inferred yosys -p "read_verilog -sv sys/component_lut.sv; hierarchy -top component_lut; proc; opt; memory_dff; memory_collect; write_json \"$OUT/inferred.json\""
run resource python3 tests/verify_resource.py "$OUT/primitive.json" "$OUT/inferred.json"
run generate python3 tests/fixtures.py "$OUT"
run exhaustive-build verilator --cc --exe --build -Wno-fatal --top-module component_lut --Mdir "$OUT/lut" sys/component_lut.sv "$PWD/tests/exhaustive_lut.cpp"
files=("$mcl" "$OUT/identity.mcl" "$OUT/stress.mcl")
if [[ -n "${PROFILE:-}" ]]; then files+=("$PROFILE"); fi
sha256sum "${files[@]}" >"$OUT/profiles.sha256"
for i in "${!files[@]}"; do
    run "grid-$i" "$OUT/lut/Vcomponent_lut" "${files[i]}"
done
run reference python3 "$CONVERTER/tests/component_exhaustive.py" "$mcl"
if [[ -n "${PROFILE:-}" ]]; then run profile-reference python3 "$CONVERTER/tests/component_exhaustive.py" "$PROFILE"; fi
run routes python3 tests/run_component.py "$CONVERTER" "$MAIN" "${extra[@]}"
