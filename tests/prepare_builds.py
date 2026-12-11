"""Create isolated future build trees without launching FPGA tools."""
from pathlib import Path
import argparse
import subprocess

base='964714a0655ca10321c735da2dfb7d828d9966e0'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('destination',type=Path)
parser.add_argument('revision',help='tested feature commit')
args=parser.parse_args()
destination=args.destination.resolve()
repo=Path(__file__).resolve().parents[1]

def git(*args):
    return subprocess.check_output(['git','-C',repo,*args],text=True).strip()

feature=git('rev-parse','--verify',args.revision+'^{commit}')
git('merge-base','--is-ancestor',base,feature)
macro=b'set_global_assignment -name VERILOG_MACRO "MISTER_COMPONENT_LUT=1"'
configs=(('stock',base),('off',feature),('on',feature))
assert repo not in destination.parents and repo!=destination
destination.mkdir(parents=True,exist_ok=True)
assert not any((destination/name).exists() for name,_ in configs)
for name,rev in configs:
    tree=destination/name
    git('worktree','add','--detach',tree,rev)
    qsf=tree/'Saturn.qsf'
    lines=qsf.read_bytes().splitlines(keepends=True)
    assert sum(line.strip()==macro for line in lines)==(name!='stock')
    if name=='off':
        lines=[line for line in lines if line.strip()!=macro]
    raw=b''.join(lines)
    assert b'SEED 1' in raw and b'GENERATE_RBF_FILE ON' in raw
    assert b'MISTER_DEBUG_NOHDMI' not in raw and raw.count(b'NUM_PARALLEL_PROCESSORS ALL')==1
    raw=raw.replace(b'NUM_PARALLEL_PROCESSORS ALL',b'NUM_PARALLEL_PROCESSORS 4')
    qsf.write_bytes(raw)
    print(name,rev,'LUT',macro in raw,'seed 1, processors 4')
on=(destination/'on/Saturn.qsf').read_bytes().splitlines(keepends=True)
assert b''.join(x for x in on if x.strip()!=macro)==(destination/'off/Saturn.qsf').read_bytes()
