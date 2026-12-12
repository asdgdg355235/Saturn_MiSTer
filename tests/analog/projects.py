"""Compare effective source, pin and timing assignments with 023cb7b."""
from pathlib import Path
import os, subprocess as sp, re
from collections import Counter
root=Path(__file__).resolve().parents[2]
before=Path(os.environ['BEFORE']).resolve()
out=Path(os.environ['OUT'])
assert sp.check_output(['git','rev-parse','HEAD'],cwd=before,text=True).strip()=='023cb7ba90e0a52b08009cafb52c7b1388be231f'
def manifest(path,project):
    lines=sp.check_output(['tclsh',root/'tests/analog/assignments.tcl',project],cwd=path,text=True)
    (out/(path.name+'-'+project+'.assignments')).write_text(lines)
    return Counter(lines.splitlines())
for p in before.glob('*.qsf'):
    assert p.read_bytes()==(root/p.name).read_bytes()
    a,b=manifest(before,p.stem),manifest(root,p.stem)
    assert a==b,(a-b,b-a)
    print('PASS',p.stem,'same effective assignments',sum(a.values()))
assert Path('sys/pll_cfg_native.qip').read_text()==''.join(
    l for l in Path('sys/pll_cfg.qip').read_text().splitlines(True) if 'pll_cfg_hdmi' not in l)
native=manifest(root,'Saturn_Analog')
original=manifest(before,'Saturn')
pins=lambda m:Counter(x for x in m.elements() if 'set_location_assignment' in x)
assert pins(native)==pins(original)
text='\n'.join(native)
assert 'Saturn_Analog' in Path('Saturn_Analog.qpf').read_text()
for k in ('5CSEBA6U23I7','GENERATE_RBF_FILE ON','SEED 1','NUM_PARALLEL_PROCESSORS ALL',
          'sys/native_vs_guard.v','rtl/pll.qip','sys/pll_audio.qip','sys/pll_cfg_native.qip','sys/yc_out.sv',
          'sys/hps_io.sv','sys/audio_out.sv','sys/sysmem.sv','hdmi_i2c','sys/component_lut.sv'):
    assert k in text,k
for k in ('ascal','pll_hdmi','hdmi_width','hdmi_height','spi_sck','scaler_flt','FAST_OUTPUT_REGISTER ON -to HDMI',
          'shadowmask.sv','ddr_svc.sv','/alsa.sv','MISTER_DUAL_SDRAM','MISTER_DEBUG_NOHDMI'):
    assert k not in text,k
print('PASS analog sources, pin locations and timing scope')
with (out/'unsupported.log').open('w') as f:
    result=sp.run(['iverilog','-g2012','-DMISTER_DUAL_SDRAM','-DMISTER_ANALOG_ONLY','-DMISTER_DISABLE_ALSA',
                   '-s','sys_top','-o',out/'reject','sys/sys_top.v'],stdout=f,stderr=sp.STDOUT)
assert result.returncode and 'ERROR_analog_only_requires_single_SDRAM' in (out/'unsupported.log').read_text()
print('PASS intentional rejection of dual-SDRAM combination')
# Protect old NOHDMI token semantics in addition to the release presets.
for src in ('sys/sys_top.v','Saturn.sv','sys/video_freak.sv'):
    def tokens(tree):
        opts=['-DMISTER_DEBUG_NOHDMI','-DMISTER_DISABLE_ALSA','-DMISTER_COMPONENT_LUT']
        (out/'build_id.v').write_text('`define BUILD_DATE "test"\n')
        raw=sp.check_output(['iverilog','-g2012','-E','-I',out,'-o','-',*opts,src],text=True,cwd=tree)
        return re.sub(r'//[^\n]*|/\*.*?\*/|\s+', '', raw,flags=re.S)
    assert tokens(before)==tokens(root),src
print('PASS existing debug configuration unchanged')
