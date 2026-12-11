`timescale 1ns/1ps
module no_component_tb;
    bit clk,sel,strobe;
    bit [15:0] data;
    sys_top dut();
    always #5 clk=~clk;
    initial begin
        force dut.clk_sys=clk;
        force dut.io_uio=sel;
        force dut.io_strobe=strobe;
        force dut.io_din=data;
        force dut.io_dout=0;
        repeat(5) @(negedge clk);
        for(integer cmd='h6d;cmd<='h72;cmd++) begin
            sel=1;strobe=1;data=cmd;@(negedge clk);
            if(dut.gp_in[15:0]!==0) $fatal(1,"component response in omitted build");
            sel=0;strobe=0;@(negedge clk);
        end
        $display("PASS no handshake or component response");
        $finish;
    end
endmodule
