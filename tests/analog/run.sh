#!/usr/bin/env bash
# Run from the Saturn checkout with absolute inputs and a fresh destination.
set -euo pipefail
: "${BEFORE:?023cb7b checkout}" "${MAIN:?Main 11eb996}" "${CONVERTER:?converter}" "${OUT:?fresh log directory}"
mkdir "$OUT"
export PYTHONPATH="$PWD/tests:$CONVERTER:${PYTHONPATH:-}" PYTHONDONTWRITEBYTECODE=1
git rev-parse HEAD > "$OUT/revision"
git status --short > "$OUT/status"
run(){
    local log="$OUT/$1.log"
    shift
    printf '%q ' "$@" >> "$OUT/commands"
    printf '\n' >> "$OUT/commands"
    "$@" > "$log" 2>&1 || { tail -n 18 "$log";return 1; }
    echo "PASS $(basename "$log")"
}
run projects python3 tests/analog/projects.py
run hierarchy python3 tests/analog/hierarchy.py "$OUT"
run structure python3 tests/analog/structure.py "$OUT/struct"
run guard sby -f -d "$OUT/proof" tests/analog/guard.sby
run guard-lint verilator --lint-only -Wall -Wno-fatal sys/native_vs_guard.v
run main bash tests/analog/main.sh
run buses bash tests/analog/buses.sh
run pins bash tests/analog/native.sh
run audio-original python3 tests/analog/audio.py "$BEFORE" "$OUT/original"
run audio-native python3 tests/analog/audio.py . "$OUT/new" analog
diff -u <(grep '^PASS ' "$OUT/audio-original.log") <(grep '^PASS ' "$OUT/audio-native.log")
run encoders python3 tests/analog/encoders.py
run lanes bash tests/check_lanes.sh
run scan-build iverilog -g2012 -i -DMISTER_DISABLE_ALSA -DMISTER_DISABLE_ADAPTIVE -DLIGHT_SATURN \
  -DMISTER_COMPONENT_M10K -DMISTER_COMPONENT_LUT -DMISTER_ANALOG_ONLY -s scanline_tb -o "$OUT/lanes" \
  sys/native_vs_guard.v sys/sys_top.v sys/scanlines.v sys/osd.v sys/vga_out.sv sys/component_{lut,video,upload}.sv \
  tests/altsyncram_model.sv tests/scanline_tb.sv
run scan vvp "$OUT/lanes"
run raster python3 tests/run_saturn_video.py --analog
extra=()
if [[ -n "${PROFILE:-}" ]]; then extra=(--profile "$PROFILE");fi
run routes python3 tests/run_component.py "$CONVERTER" "$MAIN" --analog "${extra[@]}"
