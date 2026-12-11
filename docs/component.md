# Saturn native component output

The single-SDRAM Saturn project adds a native 17 × 17 × 17 RGB-to-YPbPr table for the eight-bit ADV7125. The console, PLL programming, HDMI scaler, deinterlacer, audio registers, framebuffer interface & timing constraints stay on the stock paths. The FPGA fit, slack, physical routing & RBF are **PENDING QUARTUS VALIDATION**.

## Source references

| Repository | Revision | Reference basis |
|---|---|---|
| asdgdg355235/Saturn_MiSTer & MiSTer-devel/Saturn_MiSTer | `964714a0655ca10321c735da2dfb7d828d9966e0` | Stock `Saturn.sv`, `sys/`, `rtl/Saturn/VDP2/`, `rtl/hps_ext.v`, `rtl/hps2cdd.sv` |
| asdgdg355235/MegaDrive_MiSTer | `b1818ee8af86aa55a176afd21b181e6f658661bc` | Byte-identical `sys/component_{lut,upload,video}.sv`, mixer, OSD, output mux & regression basis |
| asdgdg355235/NES_MiSTer | `b26df205486c9762df489f6af1be499276447179` | Identical corrected `component_lut` engine, including integer AW |
| asdgdg355235/Main_MiSTer | `11eb99665f0393b57f6a8885d8ce713d899d0b9d` | `component::parse`, `component::upload`, `component_init`, `component_toggle`, `support/saturn/saturn.cpp` |
| asdgdg355235/Misterfpga-ICC-profile-converter | `da95c45992dc3e0f54cd56b89460b368515d5146` | `mister_gamma/component.py` Geometry, `tests/component_exhaustive.py`, `docs/component17/monitor3.mcl` |

## Video & clock path

VDP2 composes the image. `Saturn.sv` passes RGB888 through `cofi`, both light-gun overlays & horizontal cropping before `video_mixer`. The existing parameters are LINE_LENGTH 8, HALF_DEPTH 0 & GAMMA 1. The pixel enable is DCLK. The VDP2 divider advances on SYS_CE_R every other system clock. DOT_CE_R alone gives one pulse per eight clocks, adding DOT_CE_F in high resolution gives one per four. LIGHT_SATURN selects TVMD_MASK 0x81F3, which masks HRESO bit 2. The 224/240-line modes & PAL 256-line mode share the same final mixer. The two interlace densities supply the same field interface here.

The new gamma output carries the RGB value captured alongside the legacy gamma result. The mixer registers both on the same pixel event. Feature-on declares the RGB input nets at module scope to avoid implicit one-bit nets outside the stock generate branches. `video_freak` still supplies final DE. `VGA_F1` follows FIELD, while `HDMI_BOB_DEINT` follows status bit 29. The raw lane uses a matched scanline stage & the same OSD mask as the legacy lane. Both see the same overlay position. HDMI Direct Video, scaler, bob deinterlacing, framebuffer & YC use the original signals. The native enable follows the raw lane through three scanline clocks & four OSD clocks.

Only native analog YPbPr can select the corrected stream. Scaled video, framebuffer, YC, disabled analog, VGA_DISABLE & a non-native mixer route block activation. The stock Saturn mixer ties scandoubler & HQ2x low. The native encoder aligns RGB & legacy YPbPr bypass by four video clocks when built with the LUT. Separate sync & raster validity chains guard the first sync and first active pixel. A delayed encoding tag prevents stale RGB data in component mode. Component black in physical channel order is 0x800080.

| Signal | High six bits | Low two bits in descending order |
|---|---|---|
| Pr | VGA_R | SDIO_DAT[3], SDIO_DAT[2] |
| Y | VGA_G | SDIO_CLK, SDIO_CMD |
| Pb | VGA_B | SDIO_DAT[1], SDIO_DAT[0] |

All bits come from the same selected pixel. No PWM or additional line/frame store is used. When `av_dis` is asserted, the analog pins float. With analog enabled, `mcp_en | sd_cd` selects the six low bits. SD storage owns those pins otherwise. The original VGA_DISABLE, composite-sync, sync-on-green & LED paths remain in place.

`sys/pll_q17.qip` selects `rtl/pll.qip`. Its nominal outputs in `rtl/pll/pll_0002.v` are 57.272799 & 114.545598 MHz. `clk_sys` drives both CLK_VIDEO & hps_io. HPS_BUS[36] returns this clock to sys_top as the uploader clock. The RAM is still dual port with separate clock inputs. The request, mode, acknowledgement, route, active & reset synchronizers stay intact. Reset asserts asynchronously and releases through two clock edges. The video side applies requests on rising VS. The acknowledgement covers draining pixels before writes can resume.

The management sequencer runs at 50 MHz. Writes to addresses 0, 4, 7 & 2 set the reconfiguration mode, M counters, K fraction & start. With N bypassed, add the low two bytes of M, add K/2³², multiply by 50 MHz & divide by 8 for video or 4 for RAM. The clock targets in the audio enable code differ from the decoded values by less than 1.1 Hz.

| PAL | DOTSEL | M word | K word | Video MHz | Four clocks ns |
|---|---|---|---|---:|---:|
| 0 | 0 | 00000404 | 9986B96D | 53.748199875 | 74.4211 |
| 0 | 1 | 00020504 | 29E4D329 | 57.272799000 | 69.8412 |
| 1 | 0 | 00000404 | 8A3D70A4 | 53.375000000 | 74.9415 |
| 1 | 1 | 00020504 | 1999999A | 56.875000001 | 70.3297 |

## Table & loader

MCL3 v1 contains 16 header bytes & 4,913 triples of little-endian 16-bit words with the upper four bits clear. Each word stores one unsigned 12-bit Y, Pb or Pr code. Blue varies fastest, then green, then red. CRC32 covers all 29,478 payload bytes. The converter maps the last interval from 240 to 255. Fraction ties prefer red, then green, then blue. The seven registered stages keep the signed products, add 128 before shifting eight bits, clip to 0…4095 & take the upper eight bits per output. One new sample can enter on every video clock.

| UIO command | Operation |
|---|---|
| 0x6D | Probe 0xC301. Extended soft off 0x4F46 & on 0x4F4E retain the validated table. |
| 0x6E | High byte 0xC3. Low bits 7…0 report selected, eligible, requested, failed, valid, loading, ready & acknowledged. |
| 0x6F | Begin after disable & ready |
| 0x70 | Offset followed by up to 32 triples. A full packet occupies 98 words including the command. |
| 0x71 | CRC low & high words. Require all 4,913 triples before activation. |
| 0x72 | Disable & invalidate |

Main sends 153 full chunks plus 17 final vertices. Its ready & commit loops allow about 500 ms each. The FPGA can retain state across a clock pause. A prolonged stall still leaves the existing host timeout in effect. BIOS downloads & menu game reset drive the console reset chain. Framework reset invalidates the table, so Main must reload after a core restart.

Saturn CD GET 0x34 & SET 0x35 use six words in Main. The existing 10-bit saturating count prevents command wrap. Stock kept the previous SET header across deselect, so an empty transaction could repeat completion. `rtl/hps_ext.v` now clears the header on deselect. Nonblocking assignments let the current completion see its original header. The CD bridge and payload positions are unchanged. This two-line repair also applies in feature-off.

## Independent tests

Use a detached stock checkout, the Main & converter revisions above, Python with NumPy, cocotb 2.1 & pyslang, Icarus 12, Verilator 5.054, GHDL 5.0.1, Yosys 0.52 with ABC, SymbiYosys, Z3, GNU Make & a C++20 compiler. Run from this checkout with absolute paths. OUT must be a new directory. Omit PROFILE to run with the converter fixture & synthetic tables alone.

```bash
export STOCK=/absolute/path/to/stock
export MAIN=/absolute/path/to/Main_MiSTer
export CONVERTER=/absolute/path/to/Misterfpga-ICC-profile-converter
export PROFILE=/absolute/path/to/Toshiba36A42-IO8.mcl
export OUT=/absolute/path/to/new-results
bash tests/run_all.sh
bash tests/check_lanes.sh
```

`commands` records each step. Seed 3617 shuffles all 4,913 unique 36-bit writes & reads. Seed 23456 generates the nonlinear table & sample vectors. The bus test uses 0x5A77 for CD traffic & stalls, 229 for pixels. It drives the actual host trace through hps_io, hps_ext, the uploader & output pipeline. The simulation initializes the stock unreset CD completion register to zero. It clocks the actual reconfiguration controller with wait states, models its PLL output as paused clocks with changed periods & tests the separate console reset sequence. It supplies blanking during console reset. `bridge_tb.sv` implements the 64-word show-ahead vendor FIFO interface and supplies synthetic CD buffer replies.

The raster harness extracts the console's crop, overlay, mixer, sync, field & video_freak instantiations at test time. It drives synthetic post-VDP2 fields. The shell uses tagged console, YC, scaler & HDMI inputs. Icarus ignores absent producers in the targeted shell. Only test copies declare the stock procedural outputs as variables in HQ2x, pad, light-gun & CART. The formal CD harness moves initialized block-local variables to module scope & splits inout directions for Yosys. The bank proof checks combinational address equations with symbolic legal inputs. The uploader proof excludes COMMIT headers, permits arbitrary payloads & verifies no activation under that condition. Bad CRC, interrupted frame, valid commit & restart have separate simulations.

The full hierarchy diagnostics comparison tolerates only the stock diagnostic multiset. Vendor IP, VHDL & existing nonstandard net assignments limit full-console execution. Tests use extracted production modules, not a game, disc image or physical CRT. See [validation results](component-validation.md) & [future FPGA checks](component-quartus.md).

## Installation after FPGA validation

Keep the default MiSTer executable and a stock Saturn RBF. The component Saturn RBF below is a future build.

```text
/media/fat/
├── MiSTer
├── MiSTer_groovy
├── MiSTer_component
├── MiSTer.ini
├── _Console/
│   ├── NES-component-on.rbf
│   ├── MegaDrive-component-on.rbf
│   └── Saturn-component-on.rbf
├── config/
│   ├── NES_component.cfg
│   ├── MegaDrive_component.cfg
│   └── Saturn_component.cfg
└── gamma/
    └── Toshiba36A42-IO8.mcl
```

```ini
[Saturn]
main=MiSTer_component
vga_mode=ypbpr
vga_scaler=0
forced_scandoubler=0
```

Stock `CONF_STR` starts with Saturn. Main calls `user_io_get_core_name()` when forming the filename. The default name gives `Saturn_component.cfg`, a 1,025-byte enabled flag & path record. Core-name overrides can change that filename. Select the MCL through **Component LUT** and verify Active on native YPbPr. Toggle off & on, switch cores, restart and check independent settings. Use a ramp that separates adjacent eight-bit codes & inspect all six SDIO low bits together with VGA on the ADV7125 board. Check black & chroma neutrality at cold boot, BIOS load, reset, disc change & encoding changes.

Exercise 320, 352, 640 & 704 pixel widths, 224/240 lines and PAL 256, both interlace densities, both DOTSEL values & PAL/NTSC transitions. Compare field order, crop, scanlines, light guns, digital & 3D pads, cartridges, CD reads & audio to stock. Confirm HDMI, deinterlacing, Direct Video, RGB, YC, scaled output & storage still work. To restore stock, remove the Saturn override or restore the original INI, load the stock RBF & keep the default MiSTer. The saved component file can remain for future use.
