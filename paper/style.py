"""Fetches what the paper's layout needs and this repository does not hold: the official NeurIPS 2026 style file, from neurips.cc, and three small LaTeX packages when they are missing.

The style file carries no licence text, so it is downloaded and never committed. It is used unchanged, with its own "preprint" option, the one its instructions give for papers put online.
Everything lands in paper/style/, which git ignores.
"""
import hashlib, io, shutil, subprocess, sys, tarfile, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent / "style"
STYLE = "https://media.neurips.cc/Conferences/NeurIPS2026/Formatting_Instructions_For_NeurIPS_2026.zip"
SHA = "c3fc2894e83d2517ca18b66741d6c595986d97957dc08ec08bb2125a7ec4555a"
PACKAGES = "https://mirror.ctan.org/systems/texlive/tlnet/archive/{}.tar.xz"


def get(url):
    return subprocess.run(["curl", "-sSfL", "--retry", "3", url], capture_output=True, check=True).stdout


def main(tex):
    HERE.mkdir(exist_ok=True)
    sty = HERE / "neurips_2026.sty"
    if not sty.exists():
        sty.write_bytes(zipfile.ZipFile(io.BytesIO(get(STYLE))).read("neurips_2026.sty"))
    if hashlib.sha256(sty.read_bytes()).hexdigest() != SHA:
        sys.exit("paper/style/neurips_2026.sty is not the file this paper was set with.")
    look = shutil.which("kpsewhich") or str(Path(tex).with_name("kpsewhich"))
    for name in ("environ", "trimspaces", "microtype"):
        if (HERE / f"{name}.sty").exists() or subprocess.run([look, f"{name}.sty"], capture_output=True).returncode == 0: continue
        with tarfile.open(fileobj=io.BytesIO(get(PACKAGES.format(name))), mode="r:xz") as t:
            for m in t.getmembers():
                if m.isfile() and m.name.startswith(("tex/", "texmf-dist/tex/")): (HERE / Path(m.name).name).write_bytes(t.extractfile(m).read())
    print("style ready:", ", ".join(sorted(p.name for p in HERE.glob("*.sty"))))


if __name__ == "__main__":
    main(sys.argv[1])
