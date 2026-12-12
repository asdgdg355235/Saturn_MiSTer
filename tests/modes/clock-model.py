from pathlib import Path
import re,sys
rpt=Path(sys.argv[1])
lines=[list(map(str.strip,l.strip().strip(';').split(';'))) for l in rpt.read_text().splitlines() if l.startswith('; emu|pll|pll_inst|') and '; Generated ' in l]
outputs=[]
for index,div in [(0,8),(1,4)]:
    row,=[r for r in lines if re.search(r'\['+str(index)+r'\]\.[^|]+\|divclk$',r[0])]
    assert int(row[7])==div and int(row[8])==1 and abs(float(row[2])-1000/(57.272799*(1+index)))<.002
    assert abs(float(row[4]))<.002 and abs(float(row[5])-float(row[2])/2)<.002
    outputs.append(row)
assert outputs[0][14]==outputs[1][14]
vco,=[r for r in lines if r[0]==outputs[0][14]]
assert abs(float(vco[2])-1000/(57.272799*8))<.002
assert vco[14].endswith('_50') and vco[15].endswith('|refclkin')
data={'saturn_vco_name':vco[0],'saturn_vco_source':vco[15],'saturn_reference':vco[14],'saturn_vco_target':vco[16].strip('{} ')}
assert data['saturn_vco_name']==data['saturn_vco_target']
model=''.join(f'set {k} {{{v}}}\n' for k,v in data.items())
model+='set saturn_clock_names {'+' '.join(r[0] for r in outputs)+'}\n'
rpt.with_name('nominal-clock-model.tcl').write_text(model)
print(model)
