`timescale 1ns/1ps
module peripheral_tb;
    bit clk, rst_n, h, v, cross_seen, hit_seen;
    bit [6:0] drive;
    bit [3:0] kind;
    bit [7:0] l=8'hab, r=8'h34;
    wire [6:0] pad;
    wire target, hit, trigger, start;
    always #5 clk=~clk;
    lightgun gun(.CLK(clk),.RESET(!rst_n),.MOUSE(0),.MOUSE_XY(0),.JOY_X(0),.JOY_Y(0),
        .JOY(12'h090),.BTN_MODE(0),.RELOAD(0),.HDE(h),.VDE(v),.CE_PIX(1),
        .FIELD(0),.INTERLACE(0),.HRES(0),.VRES(0),.DCE_R(1),.SIZE(0),
        .SENSOR_DELAY(2),.CROSS_DRAW(target),.SENSOR(hit),.BTN_A(trigger),.BTN_START(start));
    HPS2PAD ports(.CLK(clk),.RST_N(rst_n),.SMPC_CE(1),.PDR1O(drive),.PDR1I(pad),.DDR1(7'h60),
        .PDR2O(0),.DDR2(0),.JOY1(16'habcd),.JOY2(0),.JOY1_TYPE(kind),.JOY2_TYPE(0),
        .JOY1_L2(l),.JOY1_R2(r),.JOY1_X1(0),.JOY1_Y1(0),.JOY1_X2(0),.JOY1_Y2(0),
        .JOY2_X1(0),.JOY2_Y1(0),.JOY2_X2(0),.JOY2_Y2(0),.JOY2_R2(0),.JOY2_L2(0),
        .MOUSE(0),.MOUSE_EXT(0),.PS2_KEY(0),.LGUN_P1_TRIG(trigger),
        .LGUN_P1_START(start),.LGUN_P1_SENSOR(hit),.LGUN_P2_TRIG(0),.LGUN_P2_START(0),.LGUN_P2_SENSOR(0));
    bit [2:0] mode;
    bit rd_n=1,wr_n=1,ack;
    wire [15:0] dout,abus;
    wire [24:0] addr;
    wire rd,wait_n;
    wire [1:0] we;
    CART cart(.CLK(clk),.RST_N(rst_n),.RES_N(rst_n),.CE_R(1),.CE_F(0),.MODE(mode),
       .AA(26'h654322),.ADI(16'hface),.ADO(abus),.AFC(0),.ACS0_N(mode>=4),.ACS1_N(mode<4),
       .ACS2_N(1),.ARD_N(rd_n),.AWRL_N(wr_n),.AWRU_N(wr_n),.ATIM0_N(1),.ATIM2_N(1),
       .AWAIT_N(wait_n),.MEM_A(addr),.MEM_DI(16'h5a3c),.MEM_DO(dout),.MEM_WE(we),.MEM_RD(rd),.MEM_RDY(ack));
    reg [24:0] expect_addr;
    localparam [15:0] digital=16'hcbac;
    localparam [15:0] triggers=16'hba43;
    initial begin
        repeat(5) @(negedge clk);rst_n=1;
        for(integer i=0;i<4;i++) begin
            drive=i<<5; @(negedge clk);
            if(pad[3:0]!==digital[i*4+:4]) $fatal(1,"digital pad");
        end
        kind=4;
        for(integer i=1;i<=15;i++) begin
            drive=(i%2)<<5;@(negedge clk);
            l=0; r=0;
            if(i>=12 && pad[3:0]!==triggers[(i-12)*4+:4]) $fatal(1,"trigger snapshot %d",i);
        end
        for(integer m=1;m<=5;m++) begin
            mode=m;
            case(m)
                1:expect_addr=(26'h654322>>1)&20'hfffff;
                2:expect_addr=19'h40000|((26'h654322>>1)&18'h3ffff);
                3:expect_addr=(26'h654322>>1)&21'h1fffff;
                4:expect_addr=(26'h654322>>1)&22'h3fffff;
                5:expect_addr=(26'h654322>>1)&19'h7ffff;
            endcase
            if(m>1) begin
                wr_n=0;@(negedge clk);
                if(we!==3 || dout!==16'hface || wait_n || addr!==expect_addr) $fatal(1,"cart write %d",m);
                wr_n=1;ack=1;@(negedge clk);ack=0;
                if(we!==0 || !wait_n) $fatal(1,"write ack");
            end
            rd_n=0;@(negedge clk);
            if(!rd || wait_n || addr!==expect_addr) $fatal(1,"cart read %d",m);
            rd_n=1;ack=1;@(negedge clk);ack=0;
            if(rd || !wait_n || abus!==16'h5a3c) $fatal(1,"read ack");
        end
        kind=1;
        repeat(3) begin
            for(integer y=0;y<263;y++) begin
                v=(y>=8 && y<232);
                for(integer x=0;x<427;x++) begin
                    h=x<320; @(negedge clk);
                    if(pad!=={!hit,2'b00,4'b1100}) $fatal(1,"gun");
                    if(target) cross_seen=1;
                    if(hit) hit_seen=1;
                end
            end
        end
        if(!cross_seen || !hit_seen) $fatal(1,"lightgun response");
        $display("PASS digital & 3D trigger snapshots, gun, cart read 1..5/write 2..5");
        $finish;
    end
endmodule
