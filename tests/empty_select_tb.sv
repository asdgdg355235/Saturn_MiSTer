`timescale 1ns/1ps
module empty_select_tb;
    bit clk,sel,strobe;
    bit [15:0] data;
    wire [35:0] ext;
    wire [96:0] response;
    assign ext[35:33]={1'b0,sel,strobe};
    assign ext[31:16]=data;
    hps_ext dut(.clk_sys(clk),.EXT_BUS(ext),.cd_in(97'b0),.cd_out(response));
    always #5 clk=~clk;
    initial begin
        dut.cd_out=0;
        repeat(3) @(negedge clk);
        sel=1;strobe=1;data=16'h35;
        @(negedge clk);
        for(integer i=0;i<6;i++) begin data=i;@(negedge clk);end
        sel=0;strobe=0;@(negedge clk);
        if(response[96]!==1) $fatal(1,"missing CD SET");
        sel=1;@(negedge clk);
        sel=0;@(negedge clk);
        if(response[96]!==1) $fatal(1,"empty transaction replayed previous CD SET");
        $display("PASS empty select cannot reissue CD SET");
        $finish;
    end
endmodule
