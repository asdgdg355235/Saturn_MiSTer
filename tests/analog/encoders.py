"""Run the unedited Saturn crop selector with real video_freak and YC."""
from pathlib import Path
import os,subprocess as sp
out=Path(os.environ['OUT'])
for kind,tree in (('before',Path(os.environ['BEFORE'])),('after',Path.cwd())):
    s=(tree/'Saturn.sv').read_text()
    frag=s[s.index('wire [1:0] vcrop_mode'):s.index('// Status Bit Map:')]
    tb=r"""
module encoders;
    bit CLK_VIDEO;
    bit CE_PIXEL=1, VGA_VS, forced_scandoubler;
    bit [2:0] scale;
    wire [12:0] VIDEO_ARX,VIDEO_ARY;
    wire [11:0] HDMI_WIDTH=1920,HDMI_HEIGHT=1080;
    wire [1:0] ar=0;
    wire [7:0] arx=4,ary=3;
    bit [127:0] status;
    wire VGA_DE;
    @CROP@
    bit active,hs,pal,cvbs;
    bit [23:0] color;
    assign vga_de=active;
    wire [23:0] pixels;
    wire h,v,c,de;
    yc_out yc(CLK_VIDEO,40'd71000000000,pal,cvbs,{7'd10,10'd30},
        hs,VGA_VS,hs^VGA_VS,VGA_DE,color,pixels,h,v,c,de);
    integer mode,frame,y,x,n,visible;
    bit [3:0] ctrl[8];
    longint unsigned hash;
    initial begin
        for(mode=0;mode<6;mode++)begin
            status[81:80]=mode%3;
            forced_scandoubler=(mode==4);
            scale=(mode==5);
            pal=mode[0];cvbs=mode[1];
            for(frame=0;frame<4;frame++)begin
                visible=0;
                for(y=0;y<262;y++)for(x=0;x<64;x++)begin
                    VGA_VS=(y<2);hs=x<3;active=y>=10&&y<250&&x>=10&&x<60;
                    color={8'(x*3),8'(y),8'(x+y)};
                    CLK_VIDEO=0;#2;
                    for(n=7;n>0;n--)ctrl[n]=ctrl[n-1];
                    ctrl[0]={hs,VGA_VS,hs^VGA_VS,VGA_DE};
                    if(VGA_DE)visible++;
                    CLK_VIDEO=1;#2;
                    if({h,v,c,de}!==ctrl[7] || pixels[7:0]!=0 || (cvbs && pixels[23:16]!=0))$fatal;
                    hash=(hash*64'd1099511628211)^{36'd0,pixels,h,v,c,de};
                end
                if(frame==3 && visible!=50*(mode==1?216:mode==2?224:240))$fatal(1,"crop %d %d",mode,visible);
            end
            $display("PASS crop %d lines %d PAL %d CVBS %d aggregate %h",mode,visible/50,pal,cvbs,hash);
        end
        $finish;
    end
endmodule
"""
    src=out/(kind+'-crop.sv')
    src.write_text(tb.replace('@CROP@',frag))
    obj=out/(kind+'-crop')
    flags=['-DMISTER_ANALOG_ONLY'] if kind=='after' else []
    sp.run(['verilator','--binary','--timing','-Wno-fatal','-CFLAGS','-std=c++20',*flags,'--Mdir',obj,'--top-module','encoders',src,'sys/video_freak.sv','sys/math.sv','sys/yc_out.sv'],cwd=tree,check=True)
    lines=sp.check_output([obj/'Vencoders'],text=True)
    data=[l for l in lines.splitlines() if l.startswith('PASS')]
    print(*data,sep='\n')
    assert len(data)==6
    if kind=='before':expected=data
    else:assert data==expected
