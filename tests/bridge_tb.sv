`timescale 1ns/1ps
// Functional, show-ahead FIFO for the unencrypted interface of the vendor IP.
module scfifo #(parameter add_ram_output_register="", intended_device_family="", lpm_hint="",
    lpm_numwords=64, lpm_showahead="", lpm_type="", lpm_width=18, lpm_widthu=6,
    overflow_checking="", underflow_checking="", use_eab="")
    (input clock,rdreq,wrreq,aclr,sclr,input [17:0] data, output [17:0] q,
     output full,empty,almost_empty,almost_full,output [1:0] eccstatus, output [5:0] usedw);
    bit [17:0] words[64];
    bit [6:0] w,r;
    assign full=w-r==7'd64;
    assign empty=w==r;
    assign q=words[r[5:0]];
    always @(posedge clock) begin
        if(wrreq) begin
            if(full) $fatal(1,"overflow");
            words[w[5:0]]<=data; w<=w+1'b1;
        end
        if(rdreq) begin
            if(empty) $fatal(1,"underflow");
            r<=r+1'b1;
        end
    end
endmodule
module bridge_tb;
    bit clk,sel,strobe,rst_n,hdata,comclk,act,ce,ready;
    bit [15:0] din,buffer_data;
    wire [35:0] ext;
    wire [12:0] addr;
    wire rd,ck,audio;
    wire [17:0] data;
    assign ext[35:33]={1'b0,sel,strobe};
    assign ext[31:16]=din;
    HPS2CDD dut(.CLK(clk),.RST_N(rst_n),.EXT_BUS(ext),.CDD_CE(ce),
        .CD_HDATA(hdata),.CD_COMCLK(comclk),.CDD_ACT(act),.CDD_WR(act),.CDD_DI(16'h23),
        .CD_BUF_ADDR(addr),.CD_BUF_DI(buffer_data),.CD_BUF_RD(rd),.CD_BUF_RDY(ready),
        .CD_CK(ck),.CD_DATA(data),.CD_AUDIO(audio));
    always #5 clk=~clk;
    integer cycles=0,received=0,starts=0,reads=0;
    always @(negedge clk) begin
        cycles=cycles+1;
        ce=cycles%8==0;
        if(dut.CDD_IO_START) starts=starts+1;
        if(rd) begin
            if(addr!==(4096+(reads^3))) $fatal(1,"read order %h",addr);
            buffer_data=16'hc000+reads;
            reads=reads+1;
            ready=1;
        end else if(dut.CDFIFO_WR) ready=0;
        if(ck) begin
            if(!audio || data!==18'hc000+received) $fatal(1,"CD audio %d %h",received,data);
            received=received+1;
        end
        if(cycles>60000) $fatal(1,"CD transfer stalled");
    end
    task automatic word(input [15:0] d,input bit claim);
        @(negedge clk);sel=1;strobe=1;din=d;
        @(posedge clk);#1;
        if(ext[32]!==claim) $fatal(1,"owner");
    endtask
    task automatic finish_cmd;
        @(negedge clk);sel=0;strobe=0;@(posedge clk);#1;
        if(ext[32]!==0) $fatal(1,"release");
    endtask
    localparam [95:0] packet=96'h007200710070006f006e006d;
    localparam [95:0] host=96'h0123456789abcdef00340035;
    integer initial_starts;
    initial begin
        repeat(4) @(negedge clk);rst_n=1;
        repeat(32) @(negedge clk);
        initial_starts=starts;
        word(16'h35,1);
        for(int i=0;i<6;i++) word(packet[16*i+:16],1);
        finish_cmd();
        repeat(24) @(negedge clk);
        if(starts!=initial_starts+1) $fatal(1,"CD SET handoff");
        for(int i=0;i<12;i++) if(dut.CDD_STAT[i]!==packet[8*i+:8]) $fatal(1,"SET payload");
        act=1; @(negedge clk);act=0;
        fork
            begin
                for(int k=0;k<96;k++) begin
                    @(negedge clk);hdata=host[k];comclk=1;
                    repeat(2) @(negedge clk);comclk=0;
                    repeat(2) @(negedge clk);
                end
            end
            begin
                for(int frame=0;frame<154;frame++) begin
                    word(16'h70,0);
                    for(int j=0;j<97;j++) word(j%2?16'h35:16'h34,0);
                    finish_cmd();
                end
            end
        join
        if(starts!=initial_starts+1 || received!=1176 || reads!=1176) $fatal(1,"CD state %d %d %d",starts,received,reads);
        word(16'h34,1);
        if(ext[15:0]!==1) $fatal(1,"request");
        for(int i=0;i<6;i++) begin
            word(0,1);
            if(ext[15:0]!==host[16*i+:16]) $fatal(1,"GET %d %h",i,ext[15:0]);
        end
        finish_cmd();
        $display("PASS CD SET/GET, 96 serial bits, 1176 audio words concurrent with 154 collision frames");
        $finish;
    end
endmodule
