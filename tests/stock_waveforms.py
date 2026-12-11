"""Compare feature-off FPGA outputs to stock under the same raster stimulus."""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
bench = root / "tests/stock_paths_tb.sv"
with tempfile.TemporaryDirectory() as tmp:
    reference = None
    for tree in [Path(sys.argv[1]).resolve(), root]:
        exe = Path(tmp) / "sim"
        subprocess.run(["iverilog","-g2012","-i","-s","stock_paths_tb","-o",exe,bench,
                        "sys/sys_top.v","sys/vga_out.sv"],cwd=tree,check=True)
        data = subprocess.check_output(["vvp",exe])
        trace = b"\n".join(line for line in data.splitlines() if line[:1].isdigit())
        assert len(trace.splitlines()) == 5983
        if reference is not None:
            assert trace == reference
        reference = trace
        print(tree.name, hashlib.sha256(trace).hexdigest())
