#!/usr/bin/env bash
set -euo pipefail
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
iverilog -g2012 -i -DMISTER_DISABLE_ALSA -DMISTER_DISABLE_ADAPTIVE -DLIGHT_SATURN \
  -DMISTER_COMPONENT_M10K -DMISTER_COMPONENT_LUT -s scanline_tb -o "$out/test" \
  sys/sys_top.v sys/scanlines.v sys/osd.v sys/vga_out.sv sys/component_{lut,video,upload}.sv \
  tests/altsyncram_model.sv tests/scanline_tb.sv
vvp "$out/test"
ghdl -a --std=08 --workdir="$out" sys/ascal.vhd
ghdl -e --std=08 --workdir="$out" ascal
echo "PASS GHDL scaler elaboration"
