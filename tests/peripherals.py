"""Compile the stock procedural outputs as SV variables in the test directory."""
from pathlib import Path
import subprocess
import tempfile
import re

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    sources=[]
    for source,ports in [('rtl/hps2pad.sv','PDR1I PDR2I'),
                         ('rtl/Saturn/CART.sv','MEM_A MEM_DO MEM_RD MEM_WE'),
                         ('rtl/lightgun.sv','BTN_A BTN_B BTN_C BTN_START SENSOR')]:
        text=Path(source).read_text()
        for name in ports.split():
            text,count=re.subn(r'\boutput\b(?=[^\n,;]*\b'+name+r'\b)','output logic',text)
            assert count==1,name
        path=d/Path(source).name
        path.write_text(text)
        sources.append(path)
    subprocess.run(['verilator','--binary','-CFLAGS','-std=c++20','--timing','-Wno-fatal',
        '--top-module','peripheral_tb','--Mdir',d/'obj','tests/peripheral_tb.sv',
        *sources,'rtl/ps2keyboard.sv','rtl/ps2mouse.sv'],check=True)
    subprocess.run([d/'obj/Vperipheral_tb'],check=True)
