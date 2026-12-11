// Synthetic post-VDP2 scan, with real cofi, overlay, crop, mixer and video_freak.
#include "Vraster.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
struct Pixel { unsigned rgb, hs, vs, de; };
static void tick(Vraster &v) {
    v.clk_sys=0; v.eval(); v.clk_sys=1; v.eval();
}
int main() {
    Vraster v;
    // Drive blanking through the stock edge-sensitive DE generator before line zero.
    v.HBL_N=0; v.VBL_N=0; v.VS_N=1; v.HS_N=1;
    for(unsigned i=0;i<64;++i) {v.DCLK=i%8==0; tick(v);}
    Pixel history[3]{};
    unsigned total=0, modes=0, last=0, hblank=1, active=0;
    for(unsigned pal=0;pal<2;++pal)
    for(unsigned h=0;h<4;++h)
    for(unsigned lines=224;lines<=(pal?256:240);lines+=16)
    for(unsigned interlace=0;interlace<2;++interlace) {
        v.HRES=h; v.VRES=(lines-224)/16; v.INTERLACE=interlace;
        const unsigned width=(h&1?352:320)*(h&2?2:1), period=h&2?4:8;
        const unsigned columns=(h&1?455:427)*(h&2?2:1), rows=pal?313:263;
        for(unsigned field=0;field<2;++field) {
            v.FIELD=interlace && field;
            v.blend=field; v.crop=field;
            unsigned count=0;
            for(unsigned y=0;y<rows;++y)
            for(unsigned x=0;x<columns;++x) {
                unsigned red=(x+3*y)&255,green=(5*x+y)&255,blue=(x^y)&255;
                v.R=red; v.G=green; v.B=blue;
                v.HS_N=!(x>=width+12 && x<width+36);
                const unsigned half=v.FIELD?columns/2:0;
                v.VS_N=!(y*columns+x>=columns+half && y*columns+x<4*columns+half);
                v.HBL_N=x<width; v.VBL_N=y>=8 && y<8+lines;
                unsigned rgb=red*65536+green*256+blue;
                unsigned mixed=v.blend && !hblank ? ((rgb&0xfefefe)>>1)+((last&0xfefefe)>>1) : rgb;
                last=rgb; hblank=!v.HBL_N;
                // The crosshair is combinational at the output of cofi.
                v.gun1=x==31; v.gun2=x==47;
                if(v.gun1) history[0].rgb=0xff0000;
                if(v.gun2) history[0].rgb=0x00ff00;
                unsigned cut=field?(width==704 || interlace?4:2):0;
                if(field && (x<=cut || x>width-cut)) history[0].rgb=0;
                v.DCLK=1; tick(v);
                if(!v.CE_PIXEL) return 2;
                v.DCLK=0; tick(v);
                unsigned regular=(v.VGA_R<<16)|(v.VGA_G<<8)|v.VGA_B;
                Pixel p=history[2];
                if(total>10 && (!v.COMPONENT_NATIVE || v.COMPONENT_RGB!=p.rgb ||
                   regular!=p.rgb || v.VGA_DE!=p.de || v.VGA_HS!=p.hs ||
                   v.VGA_VS!=p.vs || v.VGA_F1!=v.FIELD)) {
                    std::fprintf(stderr,"x=%u y=%u mode=%u field=%u raw=%06x legacy=%06x expected=%06x DE/HS/VS=%d%d%d expect %d%d%d\n",
                        x,y,modes,field,v.COMPONENT_RGB,regular,p.rgb,v.VGA_DE,v.VGA_HS,v.VGA_VS,p.de,p.hs,p.vs);
                    return 1;
                }
                count+=v.VGA_DE;
                for(unsigned i=2;i<period;++i) {
                    tick(v);
                    if(v.CE_PIXEL || v.COMPONENT_RGB!=regular) return 3;
                }
                history[2]=history[1];history[1]=history[0];
                history[0]={mixed,unsigned(!v.HS_N),unsigned(!v.VS_N),unsigned(v.HBL_N&&v.VBL_N)};
                ++total;
            }
            if(count!=lines*width) return 4;
            active+=count;
        }
        ++modes;
        std::printf("PASS %s %ux%u %s CE/%.0f\n",pal?"PAL":"NTSC",width,lines,
                    interlace?"interlaced":"progressive",double(period));
    }
    std::printf("PASS %u modes, %u samples, %u active\n",modes,total,active);
}
