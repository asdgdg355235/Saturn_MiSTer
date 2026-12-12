"""Compare enabled, omitted and secondary builds at the source and shell boundaries."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

stock = Path(sys.argv[1]).resolve()
root = Path.cwd()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=stock,text=True).strip()=='964714a0655ca10321c735da2dfb7d828d9966e0'
macro='MISTER_COMPONENT_LUT'
components=[macro,'MISTER_COMPONENT_M10K']
assert not subprocess.check_output(['git','diff','--name-only','964714a','--',
    'sys/sys_dual_sdram.tcl','files.qip',
    'rtl/pll.qip','rtl/pll','rtl/hps2cdd.sv','rtl/Saturn','rtl/hps2pad.sv','rtl/lightgun.sv'])
for file in ('component_video','component_lut','component_upload'):
    assert Path('sys/sys.qip').read_text().count(' '+file+'.sv ')==1

with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    (tmp/'build_id.v').write_text('`define BUILD_DATE "test"\n')
    def preprocess(tree, flags):
        sources=['Saturn.sv','sys/sys_top.v','sys/video_mixer.sv','sys/gamma_corr.sv','sys/osd.v']
        out=subprocess.check_output(['iverilog','-g2012','-E','-I',tmp,'-o','-',*flags,*sources],
            text=True,cwd=tree)
        return re.sub(r'//[^\n]*|/\*.*?\*/|\s+', '', out, flags=re.S)

    for qsf in sorted(root.glob("*.qsf")):
        text=qsf.read_text()
        defs=re.findall(r'VERILOG_MACRO\s+"(\w+)=1"',text)
        if qsf.name=='Saturn_Analog.qsf':
            assert set(defs)==set(['MISTER_DISABLE_ALSA','MISTER_DISABLE_ADAPTIVE','LIGHT_SATURN','MISTER_ANALOG_ONLY',*components])
            assert 'source sys/sys_analog.tcl' in text and 'sys_dual_sdram' not in text
            for lut in (True,False):
                opts=['-D'+d for d in defs if lut or d!=macro]
                native=preprocess(root,opts)
                assert ('component_uploadlut_control(' in native)==lut
                assert 'vgaclk_ddr(' in native and 'vga_clk_sw(' not in native
                assert 'hdmiclk_ddr(' not in native and 'hdmi_osd(' not in native
            continue
        single=qsf.name=='Saturn.qsf'
        dual='source sys/sys_dual_sdram.tcl' in text
        if dual:
            defs.append('MISTER_DUAL_SDRAM')
        if single:
            assert all(x in defs for x in ['MISTER_DISABLE_ALSA','MISTER_DISABLE_ADAPTIVE','LIGHT_SATURN',*components])
            assert 'MISTER_DEBUG_NOHDMI' not in defs and 'SEED 1' in text
            on=preprocess(root,['-D'+a for a in defs])
            for fragment in ('component_uploadlut_control(', '.COMPONENT_RGB(COMPONENT_RGB)',
                             'component_scanlines(','.HDMI_BOB_DEINT(bob_deint)', '.LFB_BASE(LFB_BASE)'):
                assert fragment in on,fragment
            defs.remove(macro)
        else:
            assert qsf.read_bytes()==(stock/qsf.name).read_bytes()
            assert not set(components)&set(defs)
        flags=['-D'+a for a in defs]
        reference=preprocess(stock,flags)
        for accidental in ([False,True] if dual else [False]):
            opts=flags+(['-D'+s for s in components] if accidental else [])
            omitted=preprocess(root,opts)
            assert omitted==reference and not re.search('component_upload|COMPONENT_RGB|lut_reply|native_delay',omitted)
            if dual:
                assert 'SDRAM2_DQ' in omitted
            subprocess.run(['iverilog','-g2012','-i',*opts,'-s','no_component_tb','-o',tmp/'tb',
                'sys/sys_top.v','tests/no_component_tb.sv'],check=True)
            subprocess.run(['vvp',tmp/'tb'],check=True)
            print('PASS shell and video identical',qsf.name,'accidental LUT',accidental)
