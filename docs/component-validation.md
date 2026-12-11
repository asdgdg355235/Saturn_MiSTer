# Saturn independent validation

**READY FOR QUARTUS VALIDATION** for the single-SDRAM project. The independent regressions pass. The console still needs a fit, timing analysis & a hardware test. The source revisions, clock calculations & commands are in [component.md](component.md).

## Acceptance matrix

| Status | Scope | Evidence |
|---|---|---|
| PASS | Tetrahedral interpolation | Verilator, 16,777,216 RGB inputs per fixture × 4 fixtures, zero mismatches across 201,326,592 twelve-bit codes. See `grid-0.log` through `grid-3.log`. |
| PASS | Addressing & memory | Inferred & primitive-model RAM each passed independent write & read permutations of 4,913 unique words with both shared-rate (10/10 ns) & asynchronous (14/10 ns) clocks. Yosys port checks and symbolic address bounds passed in `banks.log`, `resource.log` & `formal.log`. |
| PASS | Video conditioning | 40 synthetic region, width, height & interlace combinations, two fields each. 15,505,560 samples including 9,547,776 active pixels. See `raster.log`. |
| PASS | DAC, alignment & modes | 29,738 top-level DAC/sync checks per fixture. Two RAM configurations each compared 29,745 consecutive pixels per fixture. Both lanes passed 1,200 gamma toggling samples at CE/8 & CE/4. See `routes.log` & `lanes.log`. |
| PASS | Startup & latency | Four-state unknown DE, first blank, first HSync, first active, RGB/YPbPr changes & core reset. Legacy bypass follows the stock encoder by four clocks. See `startup.log` & `routes.log`. |
| PASS | PLL, BIOS & reset | Four decoded rates, wait states, pauses during transfer, commit & active video, 1,024 changing pixels through reconfiguration, simulated BIOS download, game reset & stopped-clock reset. Both RAM types passed in `shared.log`. |
| PASS | ARM protocol | Native build of production parser, uploader & config code. 154 chunks, CRC rejection, invalid formats, interrupted writes, valid commit, capability, unsupported core, persistence & 20 retained-table toggles. See `traffic.log`, `loader.log`, `shared.log`, `routes.log` & `proof.log`. |
| PASS | CD isolation & audio | Production hps_io and hps_ext on a shared bus, 0x0034/35 collisions, 2,077-word saturation test, CD traffic around each chunk. HPS2CDD passed 96 serial bits & 1,176 audio words concurrent with 154 collision frames. See `cdd.log`, `shared.log`, `empty.log` & `formal.log`. |
| PASS | Peripherals | Digital pad nibbles, 3D trigger snapshot, light-gun sensor, overlay & buttons, cart modes 1–5 reads and 2–5 writes with simulated memory replies. GHDL checked four enable chains for 100,000 cycles at each clock target. See `pads.log` & `ce.log`. |
| PASS | Feature omission & variants | 5,983 identical stock/off DAC & HDMI samples. No component response, raw lane or alignment pipeline with the macro omitted. STV, STV_DS, Saturn_DS & Saturn_Q13 omit the LUT. All three dual projects also passed with accidental LUT macros. See `waveform.log`, `omitted.log` & `variants.log`. |
| PASS | Legacy display isolation | Routing test for tagged HDMI, Direct Video, scaler, framebuffer, YC, RGB, analog disable, SDIO ownership, SOG & OSD. Scaler VHDL elaboration passed. Stock bob, field & LFB connections remain in the source. |
| BLOCKED | Full mixed-language game run | Existing vendor PLL, HPS, RAM, FIFO & HDMI dependencies and stock HDL dialect limit full simulation. Pyslang reported the same 211 errors & 119 warnings on stock, off & on. This comparison only detects new diagnostics. |
| BLOCKED | Exact Toshiba filename association | The prior Mega Drive regression fixture matches SHA-256 below. MCL3 carries no display ID. The original filename & eight-bit calibration provenance remain unconfirmed. |
| PENDING QUARTUS VALIDATION | Capacity, mapping, timing, physical DAC pins & RBF | See [the build handoff](component-quartus.md). |
| PENDING HARDWARE VALIDATION | CRT, DAC, console & disc | Check BIOS startup, real games, disc changes & CD audio, controls, timing switches, interlace, HDMI and calibration on the target board. |

## Numerical results

The integer oracle walks a sorted simplex with strides 289, 17 & 1. It compares every result including ties, grayscale, full-scale endpoints & the last 15-code interval. The ICC tool separately compares fixed interpolation to unquantized fractions. This second comparison measures quantization, in units of one stored 12-bit code.

| Fixture | SHA-256 | Max absolute quantization | Mean absolute quantization |
|---|---|---:|---:|
| monitor3.mcl, IO6 | `262ef693e26f2aa66cd6578e7e0a5ce240160197dac98108e10416ad2faf14bd` | 1.795833 | 0.252290 |
| Prior Mega Drive component(2).mcl | `86ed37b05b882aeb2dbeed23ab7bb195f6ed99bdc92f2e893f1dccee4ad52008` | 2.129167 | 0.247009 |
| Identity | `b8f788a0c089af2d8a084a91cc1e1359358f70da0a0e2669ad0daa14a1e73e11` | Fixed oracle only | Fixed oracle only |
| Synthetic nonlinear | `fc9e125daaee82a1f18df6ce7787ad23c633543df4aabb3014ebbe2d11be572b` | Fixed oracle only | Fixed oracle only |

The synthetic scan covers widths 320, 352, 640 & 704 for NTSC 224/240 and PAL 224/240/256. Each case drives progressive or alternating field parity with half-line sync offsets. The test samples final image data, sync, CE spacing, field, DE, blanking, crop, cofi blending & both overlay colors. Separate checks drive all four scanline levels through both OSD lanes. VDP2 internal composition, weave versus bob image quality & the physical PLL lock interval remain outside these measurements.

## Memory & logic estimates

Synthesis with `synth_intel_alm` compared the isolated encoder to the uploader + video wrapper including that encoder. The wrapper exposes distinct clocks to check both RAM ports. Saturn connects both clocks to its system PLL output. The estimates exclude the rest of the console, extra scanline processing, the shared OSD changes & physical packing.

| Yosys cell class | Stock vga_out | Wrapper | Difference |
|---|---:|---:|---:|
| MISTRAL_FF | 278 | 1,509 | +1,231 |
| MISTRAL_ALUT2…6 | 318 | 1,596 | +1,278 |
| MISTRAL_ALUT_ARITH | 39 | 553 | +514 |
| MISTRAL_MUL18X18 | 0 | 9 | +9 |
| altsyncram | 0 | 8 | +8 |

| Bank | Depth × width | Read/write bits | Logical bits |
|---|---:|---:|---:|
| 0 | 729 × 36 | 10 / 10 | 26,244 |
| 1 | 648 × 36 | 10 / 10 | 23,328 |
| 2 | 648 × 36 | 10 / 10 | 23,328 |
| 3 | 576 × 36 | 10 / 10 | 20,736 |
| 4 | 648 × 36 | 10 / 10 | 23,328 |
| 5 | 576 × 36 | 10 / 10 | 20,736 |
| 6 | 576 × 36 | 10 / 10 | 20,736 |
| 7 | 512 × 36 | 9 / 9 | 18,432 |

The netlists contain 176,868 bits. No constant or repeated address wires appeared at the checked ports. Inferred memory and explicit CLOCK0-write/CLOCK1-read macros agree. No mapped MLAB appeared in the isolated wrapper. Lint reports narrowing at bank 7 where `linear()` returns ten bits for a nine-bit port. The symbolic range check proves the upper bit is zero for every legal bank-7 address. Logical negations of constant parity masks, arithmetic widening, register initialization & mixed sync/async reset diagnostics remain visible in `lint.log`. The address proof uses a two-step bounded run over combinational assertions. The CD & no-COMMIT proofs use ABC PDR.

## Regression repairs

Stock `rtl/hps_ext.v` retained 0x35 after deselect. A select pulse without a single strobe repeated the previous completion, even though no new CD word arrived. ABC found a counterexample at step 4. Icarus reproduced a second toggle after a valid six-word SET. Clearing cmd on deselect eliminated it. The empty-select test, isolation proof, CD bridge, register transfer & full host replay all passed afterward. The 10-bit saturating counter needed no change. Feature-off retains this isolated correction, so only the shell and video paths have the stock-equivalence claim.

Harness corrections included restoring the transcript clock & its settle interval, priming the edge-sensitive DE generator with blanking, using Verilator 5.054 for block-local initialization, enabling C++20 for timed benches & sizing the synthetic FIFO occupancy subtraction to seven bits for wraparound. A strict HDL parser required test-only output variable declarations for peripheral simulation. The production arithmetic, precision, timing, upload engine & console subsystems received no workarounds.
