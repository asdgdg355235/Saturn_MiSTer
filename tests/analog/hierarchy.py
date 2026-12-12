from pathlib import Path
import subprocess as sp,tempfile,re,sys
from collections import Counter
from compare_elaboration import check
if sys.argv[1]=='--emit':
    mode=sys.argv[2]
    check(Path.cwd(),Path(sys.argv[3]),mode!='off',mode!='normal',Path(sys.argv[4]))
    sys.exit()
out=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp)/'build_id.v').write_text('`define BUILD_DATE "test"\n')
    for mode in ('normal','analog','off'):
        path=out/(mode+'.hierarchy')
        result=sp.run([sys.executable,__file__,'--emit',mode,tmp,path],stdout=sp.PIPE,stderr=sp.STDOUT,text=True,check=True)
        (out/(mode+'.slang')).write_text(result.stdout)
        errors=Counter((Path(f).name,kind,msg) for f,kind,msg in re.findall(r'^(.*?):\d+:\d+: (warning|error): (.*)$',result.stdout,re.M))
        print(mode, sum(errors.values()), 'diagnostics')
        if mode=='normal': base=errors
        else: print('added',errors-base,'removed',base-errors)
        assert errors and not(errors-base)
        paths={l.split()[0]:l.split()[1] for l in path.read_text().splitlines() if l.startswith('sys_top.')}
        for leaf in ('emu.saturn','emu.CDD.hps_ext','emu.sdram1','emu.ddram','emu.PAD','emu.lightgun_p1','emu.lightgun_p2',
                     'emu.coffee','emu.video_mixer',('emu.video_mixer.genblk2.gamma' if mode=='off' else 'emu.video_mixer.genblk1.gamma'),'emu.hps_io','emu.pll','emu.pll_cfg',
                     'audio_out.i2s','audio_out.toslink','audio_out.sd_l','audio_out.sd_r','audio_out.IIR_filter',
                     'pll_audio','sysmem','vgaclk_ddr','vga_osd','csync_vga','yc_out','hdmi_i2c'):
            assert 'sys_top.'+leaf in paths,leaf
        for name in ('ascal','hdmi_osd','pll_hdmi','pll_hdmi_adj','pll_cfg_hdmi','csync_hdmi','ar_muldiv','ddr_svc',
                     'HDMI_shadowmask','hdmi_clk_sw','hdmiclk_ddr','vga_clk_sw','vga_scaler_out','emu.video_freak.scale'):
            assert ('sys_top.'+name in paths)==(mode=='normal'),name
        assert sum(v=='osd' for v in paths.values())==(2 if mode=='normal' else 1)
        assert sum(v in ('pll','pll_audio','pll_hdmi') for v in paths.values())==(3 if mode=='normal' else 2)
        assert sum(k.startswith('sys_top.vga_out.lut.bank[') and v=='altsyncram' for k,v in paths.items())==(0 if mode=='off' else 8)
        print('PASS',mode,len(paths),'instance paths')
