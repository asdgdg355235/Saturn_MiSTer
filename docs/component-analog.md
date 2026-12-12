# Saturn native analog project

Open `Saturn_Analog.qpf` for a **single SDRAM** installation with a native analog board. `Saturn.qpf` still builds the HDMI-capable core. Dual SDRAM uses the analog pins. The analog project rejects that combination.

## Video and sound

The analog project keeps both native RGB888 lanes through the existing scanline and OSD stages. `component_video` selects corrected YPbPr from pre-gamma RGB or the delayed legacy encoder output. The enabled project retains four clocks of alignment in bypass. Omitting `MISTER_COMPONENT_LUT` restores the original encoder delay. The table still contains 4,913 36-bit vertices. No new line buffer, framebuffer or PWM stage was added.

HDMI, Direct Video, scaled VGA and Linux framebuffer display are unavailable. Requests for those routes leave the native pins connected. The analog core still offers the 216/224-line crop when both forced scan doubling and the core scale selector are off. It has no HDMI geometry to gate the menu choice. Leave vertical crop disabled for the full native raster. Native RGB and YC bypass correction.

The DAC clock comes from `clk_vid` through `vgaclk_ddr` on LED_USER. VGA carries the upper six bits per component. SDIO DAT3/DAT2 carry Pr1/Pr0, CLK/CMD carry Y1/Y0 and DAT1/DAT0 carry Pb1/Pb0 when the board owns these pins. The card-detect and storage multiplexers are unchanged. The audio PLL still clocks `audio_out`. The A/V Pro board or switch 0 selects I²S. Legacy routing uses the two sigma-delta outputs and S/PDIF. Switch 1 can still put I²S on the user port.

The HDMI clock, video, sync, data enable and audio outputs are low. The HPS can still access the transmitter control bus over open-drain I²C. Main initializes it at startup, even when there is no display. No transmitter IRQ reaches the ARM. The framework returns zero for HDMI and scaler queries. Native VS supplies IRQ 0, the HPS period measurement and the wait command. The 50 MHz guard covers a stopped Saturn clock during either ACK phase of command 0x30. Other transfers still require the core clock.

## Reproduce the independent tests

Run from a clean checkout of this branch. The test inputs are absolute paths. Use Main at `11eb99665f0393b57f6a8885d8ce713d899d0b9d` and the MCL3 converter containing `docs/component17/monitor3.mcl`. The optional PROFILE adds a second real table. Omit that variable if only monitor3 is available.

```bash
set -euo pipefail
work="$(mktemp -d)"
export BEFORE="$work/original" STOCK="$work/stock"
git worktree add --detach "$BEFORE" 023cb7ba90e0a52b08009cafb52c7b1388be231f
git worktree add --detach "$STOCK" 964714a0655ca10321c735da2dfb7d828d9966e0
export MAIN=/absolute/path/to/Main_MiSTer
export CONVERTER=/absolute/path/to/converter
export PROFILE=/absolute/path/to/Toshiba36A42-IO8.mcl
OUT="$work/standard" bash tests/run_all.sh
OUT="$work/analog" bash tests/analog/run.sh
```

The runs require Bash, Python, NumPy, cocotb, pyslang, C/C++, Tcl, Icarus, Verilator, GHDL, Yosys, SBY, ABC and Z3. The analog runner compiles Main's video.cpp for the host with mocked board services. It replays the unsupported display commands on the actual RTL bus. It also compares cycle traces and synthesizes the framework with vendor and console boundaries. Slang compares diagnostics against the existing design. The legacy tree has unresolved mixed-language and strict SystemVerilog diagnostics. The test does not certify a clean whole-console simulation.

## Future compilation

Use Quartus Prime Lite 17.0 Build 595 with Cyclone V support. Prepare two empty worktrees outside the repository. Finish the on build and save its evidence before starting off. The generated projects use seed 1 and ALL processors. The off tree drops one macro assignment.

```bash
python3 tests/prepare_builds.py --analog /absolute/path/to/builds HEAD
```

For each tree in turn, change to its root. Set `mode=on` or `mode=off` to match the checkout. The following commands are for the separately authorized compilation task.

```bash
set -euo pipefail
quartus_sh --flow compile Saturn_Analog 2>&1 | tee compile.log
bash tests/analog/postfit.sh
python3 tests/archive_reports.py "$PWD" "../Saturn-analog-component-$mode-reports.tar.gz"
cp output_files/Saturn_Analog.rbf "../Saturn-analog-component-$mode.rbf"
```

On a failed attempt run the archive command separately with a unique filename before cleaning the database. Do not change project inputs during any active build. Preserve the SOF. Check the Fitter RAM Summary by hierarchy, the PLL list, entity utilization, DAC output paths, I²S fan-out and the absence of the removed display clients. Inspect the fitted netlist for all address bits. Keep exports under `netlist/` as text or Verilog.

The reporting script checks nominal clock identities, divisors, periods and phase before replacing the analysis VCO for each PAL/NTSC and DOTSEL combination. It checks both derived clocks at each available corner. A mismatch invalidates that timing pass. Inspect setup, hold, TNS, unconstrained paths, synchronizers and transfers. Compare the two builds. The inherited LED and VGA false paths and lack of an explicit SDIO output-delay budget mean a clean core slack summary alone cannot certify DAC timing.

## Eventual installation

Use this layout only after a successful fit and timing review. No programming file ships with this source change.

| Path under /media/fat | Purpose |
|---|---|
| MiSTer | Default executable |
| MiSTer_component | Existing component-aware executable |
| MiSTer.ini | Per-core override below |
| _Console/Saturn-analog-component-on.rbf | Future single-SDRAM build |
| gamma/Toshiba36A42-IO8.mcl | Your 29,494-byte MCL3 v1 profile |
| config/Saturn_component.cfg | Written by Main when saving the choice |

```ini
[Saturn]
main=MiSTer_component
vga_mode=ypbpr
vga_scaler=0
forced_scandoubler=0
direct_video=0
```

Keep the default executable on the card. Main matches the Saturn core name, resolves the configured executable under the card root and restarts into it if the file exists and differs from the running program. The file selector under **Component LUT** saves a one-byte enable flag and a 1,024-byte path. A custom core-name override changes the filename. Confirm Active and toggle correction using the same scene. Missing or invalid profiles leave the legacy route available.

Check the Toshiba 36A42 with native modes supported by the display. Verify supply-up blanking, black level, chroma neutrality, low-bit ramps, field order, OSD, gamma, audio, discs, saves, guns, controllers and SD ownership. Use a suitable monitor or measurement setup for any other raster mode. To restore HDMI, load the ordinary HDMI-capable Saturn RBF. Keep the override for component support on a compatible build or remove the Saturn override to return to the default executable.
