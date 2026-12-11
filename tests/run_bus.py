"""Run the production host trace over Saturn's shared CD and component bus."""
from cocotb_tools.runner import get_runner, get_results
from pathlib import Path
import base64
import re
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sat = (root/'Saturn.sv').read_text()
start = sat.index('always @(posedge CLK_50M) begin',sat.index('pll_cfg pll_cfg'))
end = sat.index('wire reset = RESET',start)
assert 'rtl/pll.qip' in (root/'sys/pll_q17.qip').read_text()
qip = (root/'rtl/pll.qip').read_text()
params = {base64.b64decode(k):base64.b64decode(v) for k,v in re.findall('"([A-Za-z0-9=]+)::([^:]+)::',qip)}
assert [int(params[b'gui_actual_divide_factor'+i]) for i in (b'0',b'1')] == [8,4]
assert b'50.0 MHz' in params.values()
for primitive in [False,True]:
    with tempfile.TemporaryDirectory() as tmp:
        tb = Path(tmp)/'bus.sv'
        # Give the reconfiguration trigger its own stimulus. Bios and button resets
        # are taken directly from the console download/reset block.
        harness = (root/'tests/bus.in').read_text()
        harness = harness.replace('@RECONFIG@',sat[start:end].replace('resd  <= reset;', 'resd  <= reset_pll;'))
        harness = harness.replace('@DOWNLOAD@',sat[sat.index('wire bios_download'):sat.index('wire save_download')])
        harness = harness.replace('@CONSOLE@',sat[end:sat.index('`ifndef MISTER_DUAL_SDRAM',end)])
        tb.write_text(harness)
        sources = [root/x for x in ('sys/hps_io.sv','rtl/hps_ext.v','sys/component_upload.sv',
                   'sys/component_video.sv','sys/component_lut.sv','sys/vga_out.sv')]
        if primitive:
            sources.append(root/'tests/altsyncram_model.sv')
        run = get_runner('icarus')
        run.build(sources=[tb,*sources],hdl_toplevel='bus_tb',build_dir=tmp,timescale=('1ns','1ps'),
                  defines={'MISTER_COMPONENT_M10K':1} if primitive else {})
        result=run.test(hdl_toplevel='bus_tb',test_module='saturn_bus',test_dir=tmp,
            extra_env={'TRACE':str(Path(sys.argv[1]).resolve()),'PROFILE_MCL':str(Path(sys.argv[2]).resolve())})
        assert get_results(result)==(1,0)
