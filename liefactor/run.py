"""Run a model-written chart script in a locked-down subprocess and return the figure facts."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = Path(__file__).resolve().parent / "harness.py"
CACHE = ROOT / ".cache" / "mpl"

SANDBOX = """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{work}") (subpath "{cache}") (subpath "/dev"))
"""


def sandbox_available():
    return sys.platform == "darwin" and shutil.which("sandbox-exec") is not None


def run_script(code, csv_path, timeout=90, keep_png_to=None):
    """Run `code` with a copy of csv_path as ./data.csv. Returns the harness result dict.

    The child gets no network, no API keys, and can write only in its own temp folder.
    """
    CACHE.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="liefactor_")).resolve()
    try:
        shutil.copy(csv_path, work / "data.csv")
        (work / "model_script.py").write_text(code)
        out = work / "_harness_out.json"
        cmd = [sys.executable, "-I", str(HARNESS), str(work / "model_script.py"), str(out)]
        sandboxed = sandbox_available()
        if sandboxed:
            profile = SANDBOX.format(work=work, cache=CACHE.resolve())
            cmd = ["sandbox-exec", "-p", profile] + cmd
        env = {"PATH": "/usr/bin:/bin", "HOME": str(work), "MPLBACKEND": "Agg",
               "MPLCONFIGDIR": str(CACHE), "TMPDIR": str(work)}
        try:
            proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"Timed out after {timeout} seconds.", "figure": None,
                    "sandboxed": sandboxed}
        if not out.exists():
            return {"ok": False, "error": "The script crashed the runner: " + proc.stderr[-800:],
                    "figure": None, "sandboxed": sandboxed}
        result = json.loads(out.read_text())
        result["sandboxed"] = sandboxed
        saved = result.get("saved_file")
        if keep_png_to and saved:
            src = (work / saved).resolve()
            if src.is_file() and work in src.parents and src.suffix.lower() == ".png":
                Path(keep_png_to).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(src, keep_png_to)
                result["png"] = str(keep_png_to)
        return result
    finally:
        shutil.rmtree(work, ignore_errors=True)
