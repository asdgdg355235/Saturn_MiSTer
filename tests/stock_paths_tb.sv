`timescale 1ns/1ps
module stock_paths_tb;
    reg clk=0;
    reg [23:0] rgb=0;
    reg [3:0] mode=0;
    wire ypbpr=mode[0], scaler=mode[1], yc=mode[2], direct=mode[3];
    wire [17:0] upper;
    wire [5:0] lower;
    sys_top shell(.VGA_R(upper[17:12]),.VGA_G(upper[11:6]),.VGA_B(upper[5:0]),
        .SDIO_CLK(lower[5]),.SDIO_CMD(lower[4]),.SDIO_DAT(lower[3:0]),.VGA_EN(1'b0));
    always #5 clk=~clk;
    integer i;
    initial begin
        force shell.clk_vid=clk; force shell.clk_sys=clk; force shell.clk_hdmi=clk;
        force shell.hdmi_tx_clk=clk; force shell.mcp_en=1; force shell.av_dis=0;
        force shell.VGA_DISABLE=0;force shell.vga_fb=0;
        force shell.vga_scaler=scaler;force shell.yc_en=yc;force shell.ypbpr_en=ypbpr;
        force shell.vga_data_osd=rgb; force shell.hdmi_data_osd=rgb; force shell.hdmi_de_osd=1;
        force shell.yc_o=24'h123456;force shell.direct_video=direct;
        force shell.vga_hs_osd=0;force shell.vga_vs_osd=0;force shell.vga_de_osd=1;
        repeat(4) @(negedge clk);
        for(i=0;i<6000;i=i+1) begin
            @(negedge clk);
            rgb={8'(i),8'(i*3),8'(i*7)};mode=i/53; #1;
            if(i>16) begin
                if({shell.direct_video,shell.yc_en,shell.vga_scaler,shell.ypbpr_en}!==mode) $fatal(1,"stimulus");
                if(^{upper,lower,shell.HDMI_TX_D}===1'bx) $fatal(1,"unknown video pins");
                $display("%04d %h %h %h",i,upper,lower,shell.HDMI_TX_D);
            end
        end
        $finish;
    end
endmodule
