import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / ("ev_engine.exe" if os.name == "nt" else "ev_engine")
SOURCES = ["main.cpp", "Station_finder.cpp"]


def prepare_engine():
    if os.name == "nt":
        if not ENGINE.is_file():
            raise FileNotFoundError("Compile ev_engine.exe in the project folder first.")
        return

    inputs = [ROOT / name for name in SOURCES]
    inputs.extend(ROOT.glob("*.hpp"))
    inputs.extend(ROOT.glob("*.h"))
    newest_input = max(path.stat().st_mtime_ns for path in inputs)

    if ENGINE.is_file() and ENGINE.stat().st_mtime_ns >= newest_input:
        return

    with TemporaryDirectory(dir=ROOT) as build_dir:
        binary = Path(build_dir) / "ev_engine"
        subprocess.run(
            ["g++", "-std=c++11", "-O2", *SOURCES, "-o", str(binary)],
            cwd=ROOT,
            check=True,
        )
        binary.replace(ENGINE)
