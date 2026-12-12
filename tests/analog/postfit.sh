#!/usr/bin/env bash
# Future validation only. Run once in each completed Saturn_Analog worktree.
set -euo pipefail
test -s output_files/Saturn_Analog.fit.rpt
test -s output_files/Saturn_Analog.sof
export SATURN_PROJECT=Saturn_Analog
unset SATURN_SCENARIO_SDC
quartus_sta -t tests/local_reports.tcl 2>&1 | tee nominal.log
python3 tests/modes/clock-model.py nominal-clocks.rpt
for tag in ntsc0 ntsc1 pal0 pal1; do
    SATURN_SCENARIO_SDC="$PWD/tests/modes/$tag.sdc" quartus_sta -t tests/local_reports.tcl 2>&1 | tee "$tag.log"
done
test -s output_files/Saturn_Analog.rbf
sha256sum output_files/Saturn_Analog.{sof,rbf} > programming.sha256
