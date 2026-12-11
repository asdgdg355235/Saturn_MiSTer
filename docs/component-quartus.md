# Future Quartus 17.0 validation

**PENDING QUARTUS VALIDATION**. No FPGA compilation, physical utilization, closure or programming file is part of the independent run.

## Capacity decision

The earlier Mega Drive on/off fits measured 34,193/33,665 logic-utilization ALMs, 476/441 physical M10Ks & 68/62 total DSP blocks. Use these Fitter conventions, not raw Yosys cells, for the planning comparison. No stock Saturn fit report ships in the pinned checkout.

| Fitter metric | 5CSEBA6U23I7 capacity | Mega Drive increment | Provisional maximum stock Saturn |
|---|---:|---:|---:|
| ALMs | 41,910 | 528 | 41,382 |
| M10K blocks | 553 | 35 | 518 |
| DSP blocks | 112 | 6 | 106 |

Thirty of the 35 reference M10Ks were the table itself, four per bank 0–6 plus two for bank 7. Whole-core mapping can change the other five. Keep the default until the actual Saturn fit establishes a shortage. The proposed split uses two 512 × 20 blocks per main section with one 256 × 40 tail per non-power-of-two bank. Tails have 217, 136, 136, 64, 136, 64 & 64 words. The arithmetic target is 23 M10Ks, saving 7 of 30. This is unverified. Before considering it, check Cyclone V width modes, independent clocks, mixed-port behavior, read latency & tail selection. Require separate authorization, a separate revision, unchanged throughput & latency, all-address tests including 511/512, exhaustive arithmetic & measured selection logic.

## Sequential build procedure

Only use these steps for the separately authorized compilation. Check version, device support & licensing first. From the verified checkout set WORK to a new directory outside the repository. The preparation script launches no FPGA tools. It sets four processors equally, preserves seed 1, keeps HDMI & changes only the LUT definition between off & on.

```bash
export WORK=/absolute/path/to/saturn-17
export TOOLS="$PWD/tests"
python3 tests/prepare_builds.py "$WORK" "$(git rev-parse HEAD)"
```

Run this block once per configuration in order stock, off, on. Set NAME to one of those names & use a new attempt suffix each time. Preserve any failed attempt before retrying. Never edit a project during compilation. Confirm every child exited, archive the run & inspect each result before advancing.

```bash
NAME=stock
ATTEMPT=1
cd "$WORK/$NAME"
quartus_sh --flow compile Saturn >"compile-$ATTEMPT.log" 2>&1 &
pid=$!
printf '%s pid=%s\n' "$(date -u +%FT%TZ)" "$pid" >"run-$ATTEMPT.log"
rc=0
wait "$pid" || rc=$?
printf '%s exit=%s\n' "$(date -u +%FT%TZ)" "$rc" >>"run-$ATTEMPT.log"
if [ "$rc" -eq 0 ]; then
    quartus_sta -t "$TOOLS/local_reports.tcl" >"reports-$ATTEMPT.log" 2>&1
fi
python3 "$TOOLS/archive_reports.py" "$PWD" "$WORK/$NAME-$ATTEMPT.tar.gz"
```

The QSF enables RBF generation. Archive the fresh SOF & RBF separately, log their sizes & SHA-256 values, and check for timing failures even when assembly succeeds. The report helper includes Git changes, QSF/QIP, SDC, pin files, logs, compiler reports, timing subdirectories & exported netlists. Save the original flow report before any optional EDA export.

## TimeQuest & post-fit inspection

The Tcl script requests every available operating condition, full setup & hold paths, clock-domain slack & TNS, transfers, synchronizers & unconstrained paths. Keep the nominal run. After fitting, resolve actual generated clock names, phase relationships, clock divisions & source pins in the clock report. Prepare reviewed analysis-only scenario constraints outside the project for ntsc0, ntsc1, pal0 & pal1. Each file must accurately model both related PLL outputs, phase & uncertainty using the frequencies in [component.md](component.md). No timing waiver is authorized. Re-run all corners for each mode, for example with the following command.

```bash
SATURN_SCENARIO_SDC="$WORK/modes/pal0.sdc" quartus_sta -t "$TOOLS/local_reports.tcl"
```

Verify the resulting clock periods and relationships in every scenario before using its timing numbers. The scenario files depend on the fitted clock hierarchy. Archive again after all modes. Preserve stock multicycle paths, operating temperature, HDMI & reset behavior. Check registration, path delay split, domain transfers, synchronizer fanout, request/ack drain, DAC timing and new unconstrained endpoints. The stock sys_top.sdc excepts VGA_* outputs & VGA_EN input. It gives no equivalent explicit SDIO output constraint. Positive global slack cannot validate those DAC pins.

Collect Fitter RAM & DSP details, the post-fit clock network, physical pin report & functional Verilog export in `netlist/`. Verify 729/648/648/576/648/576/576/512 logical words at 36 bits, address widths 10/10/10/10/10/10/10/9 on each side, all high address drivers, DUAL_PORT mode, registered read addresses, unregistered RAM outputs & actual blocks per bank. Check split address decoding, arithmetic products, rounding, native enable & RGB alignment. Compare on minus off for LUT cost and off minus stock for the decoder repair. Confirm feature-off has no LUT RAMs or activation logic.

Trace all 18 VGA bits & six SDIO bits including output enables. In sys_analog.tcl, SDIO_DAT[3:0] use AF28, AD26, AF23 & AF25, while SDIO_CLK/CMD use AH26 & AF27. Check SD ownership and identical pixel alignment across both groups. Require setup/hold slack ≥ 0 ns, both TNS values zero, no new unconstrained paths, no resource overflow & unchanged emulation behavior. Leave FPGA & physical display acceptance open until the corresponding evidence exists.
