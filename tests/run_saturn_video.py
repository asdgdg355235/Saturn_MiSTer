"""Compile unedited Saturn routing fragments with the real video modules."""
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
s = (root / 'Saturn.sv').read_text()
vdp = (root / 'rtl/Saturn/VDP2/VDP2.sv').read_text()
assert 'assign DCLK = DOT_CE_R | (DOT_CE_F & HRES[1]);' in vdp
assert 'assign DOT_CE_R = (DOTCLK_DIV == 3) & CE_R;' in vdp
assert 'assign DOT_CE_F = (DOTCLK_DIV == 1) & CE_R;' in vdp
assert 'assign VGA_F1 = FIELD;' in s and 'assign CLK_VIDEO = clk_sys;' in s
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    hq = (root/'sys/hq2x.sv').read_text()
    assert hq.count('output [23:0] Result') == 1
    (tmp/'hq2x.sv').write_text(hq.replace('output [23:0] Result','output reg [23:0] Result'))
    tb = (root/'tests/raster.in').read_text()
    for token, begin, end in [
        ('@VIDEO@','assign VGA_F1 = FIELD;', '//debug'),
        ('@CROP@','wire [1:0] vcrop_mode','// Status Bit Map:')]:
        lo = s.index(begin)
        tb = tb.replace(token,s[lo:s.index(end,lo)])
    (tmp/'raster.sv').write_text(tb)
    subprocess.run(['verilator','--cc','--exe','--build','-Wno-fatal','-DMISTER_COMPONENT_LUT',
        *(['-DMISTER_ANALOG_ONLY'] if '--analog' in sys.argv else []),
        '--top-module','raster','--Mdir',tmp/'obj',tmp/'raster.sv',root/'tests/raster.cpp',
        'rtl/cofi.sv','sys/video_mixer.sv','sys/video_freezer.sv','sys/gamma_corr.sv',
        'sys/video_freak.sv','sys/math.sv',tmp/'hq2x.sv','sys/scandoubler.v'],cwd=root,check=True)
    subprocess.run([tmp/'obj/Vraster'],check=True)
