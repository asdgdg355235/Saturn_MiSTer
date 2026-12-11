"""Compare the feature-omitted Verilog token streams with pinned upstream."""
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "964714a0655ca10321c735da2dfb7d828d9966e0"
SOURCES = ("Saturn.sv", "sys/sys_top.v", "sys/video_mixer.sv", "sys/gamma_corr.sv", "sys/osd.v", "sys/emu_ports.vh")


def tokens(tree, source):
    text = subprocess.check_output(["iverilog", "-g2012", "-E", "-o", "-", source], cwd=tree, text=True)
    text = re.sub(r'//[^\n]*|/\*.*?\*/', ' ', text, flags=re.S)
    return re.findall(r'"(?:\\.|[^"\\])*"|[\w$]+|[^\s]', text)


with tempfile.TemporaryDirectory() as tmp:
    for version in ("stock","feature"):
        path = Path(tmp)/version
        (path/"sys").mkdir(parents=True)
        (path/"build_id.v").write_text('`define BUILD_DATE "test"\n')
        if version == "feature":
            cfg="sys/component_config.vh"
            (path/cfg).write_bytes((ROOT/cfg).read_bytes())
        for source in SOURCES:
            content = (ROOT/source).read_bytes() if version == "feature" else subprocess.check_output(
                ["git", "show", f"{BASE}:{source}"], cwd=ROOT)
            (path/source).write_bytes(content)
    for source in SOURCES:
        assert tokens(Path(tmp)/"stock",source)==tokens(Path(tmp)/"feature",source), source
        print("PASS feature omitted, identical tokens:",source)
