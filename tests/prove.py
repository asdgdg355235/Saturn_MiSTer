"""Attach assertions to temporary source copies, never to the FPGA project."""
import subprocess
from pathlib import Path
import sys

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)

def prove(name, source, top, mode='prove'):
    (out/(name+'.sv')).write_text(source)
    (out/(name+'.sby')).write_text(f"""[options]
mode {mode}
depth 2
[engines]
{'abc pdr' if mode=='prove' else 'smtbmc z3'}
[script]
read -formal {name}.sv
prep -top {top} -flatten
[files]
{name}.sv
""")
    subprocess.run(['sby','-f',name+'.sby'],cwd=out,check=True)

# Any number of non-CD frames, arbitrary strobe spacing, CD requests and payloads.
cd = Path('rtl/hps_ext.v').read_text()
# Yosys 0.52 rejects initialized static variables in an unnamed always block.
start = cd.index('always@(posedge clk_sys) begin')
end = cd.index('old_cd <=', start)
decl = cd[cd.index('reg [15:0] cmd;',start):end]
cd = cd[:start]+decl+'\nalways@(posedge clk_sys) begin\n'+cd[end:]
# Separate unidirectional bus slices for the AIG backend. Keep both output
# drivers and all command logic. Simulations use the unchanged inout port.
cd = cd.replace("inout      [35:0] EXT_BUS,", "input [35:0] drive,")
cd = cd.replace("assign EXT_BUS[15:0]", "wire [35:0] EXT_BUS; assign EXT_BUS[35:33]=drive[35:33]; assign EXT_BUS[31:16]=drive[31:16]; assign EXT_BUS[15:0]")
cd = cd.replace('endmodule','''
reg first=1, header=1;
always @(posedge clk_sys) begin
    if (first) assume(!io_enable);
    first<=0;
    if (!io_enable) header<=1;
    else if (io_strobe) begin
        if (header) assume(io_din!=16'h34 && io_din!=16'h35);
        header<=0;
    end
    if (!first) begin
        assert(!dout_en);
        assert(io_dout==0);
        assert(cd_out==$past(cd_out));
    end
end
endmodule''')
prove('cd_isolation',cd,'hps_ext')
# Check the actual combinational read/write indices against mixed-radix
# arithmetic. Legal coordinates only. Truncation would falsify equality.
lut = Path('sys/component_lut.sv').read_text()
assert lut.count('`ifdef MISTER_COMPONENT_M10K')==1
lut = lut.replace('`ifdef MISTER_COMPONENT_M10K','''
        always @* begin
            assume(wr_r<=16 && wr_g<=16 && wr_b<=16);
            if(wen) begin
                assert(write_address < NR*NG*NB);
                assert(write_address == (wr_r/2)*NG*NB + (wr_g/2)*NB + wr_b/2);
            end
            assert(rr<NR && gg<NG && bb<NB);
            assert(linear(rr,gg,bb,NG==9,NB==9) == rr*NG*NB + gg*NB + bb);
            assert(linear(rr,gg,bb,NG==9,NB==9) < NR*NG*NB);
        end
`ifdef MISTER_COMPONENT_M10K''')
prove('bank_range',lut,'component_lut','bmc')
