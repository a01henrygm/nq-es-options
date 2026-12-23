"""Builds the iPhone app into a folder of plain files (GitHub Pages serves it).   python phone/build_site.py site
Needs Python with pip, and npm. Nothing personal goes in: no keys, no data."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT, HERE = Path(__file__).resolve().parents[1], Path(__file__).resolve().parent
PYODIDE, PLOTLY, ABI = "314.0.8", "2.35.2", "pyemscripten_2026_0_wasm32"
WHEELS = ["fastapi==0.168.4", "starlette==1.11.2", "pydantic==2.14.4", "pydantic-core==2.50.5", "python-dotenv==1.2.4", "tzdata==2026.6", "anyio==4.16.0", "idna==3.22",
          "typing-extensions==4.16.0", "typing-inspection==0.4.5", "annotated-types==0.8.0", "annotated-doc==0.0.7", "opentelemetry-api==1.46.2"]
SKIP = {"main.py", "diagnose.py", "checkconfig.py"}


def page(html: str) -> str:
    html = html.replace('href="/manifest', 'href="manifest').replace('href="/icons/', 'href="icons/')
    html = re.sub(r"https://cdn\.jsdelivr\.net/npm/plotly[^\"]+", "vendor/plotly.min.js", html)
    html = html.replace('<link rel="stylesheet" href="style.css">', '<link rel="stylesheet" href="style.css">\n<link rel="stylesheet" href="phone.css">\n<script src="shim.js"></script>')
    assert 'src="shim.js"' in html and "vendor/plotly" in html
    return html.replace("calculated on this computer", "calculated on this iPhone")


def build(out: Path):
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "frontend", out)
    (out / "index.html").write_text(page((ROOT / "frontend" / "index.html").read_text(encoding="utf-8")), encoding="utf-8")
    m = json.loads((out / "manifest.webmanifest").read_text())
    m.update(id="./", start_url="./", scope="./")
    (out / "manifest.webmanifest").write_text(json.dumps(m, indent=2))
    for f in ("worker.js", "shim.js", "phone.css"):
        shutil.copy(HERE / f, out / f)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        npm = shutil.which("npm")
        subprocess.run([npm, "install", "--prefix", str(t), "--ignore-scripts", "--no-audit", "--no-fund", f"pyodide@{PYODIDE}", f"plotly.js-dist-min@{PLOTLY}"], check=True, stdout=subprocess.DEVNULL)
        (out / "py").mkdir()
        for f in ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"):
            shutil.copy(t / "node_modules" / "pyodide" / f, out / "py" / f)
        shutil.copy(t / "node_modules" / "plotly.js-dist-min" / "plotly.min.js", out / "vendor" / "plotly.min.js")
        subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary=:all:", "--platform", ABI, "--platform", "any", "--python-version", "3.14",
                        "--implementation", "cp", "--abi", "cp314", "--abi", "none", "-d", str(t / "w"), *WHEELS], check=True)
        with zipfile.ZipFile(out / "wheels.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for w in sorted((t / "w").glob("*.whl")):
                with zipfile.ZipFile(w) as s:
                    for n in s.namelist():
                        z.writestr(n, s.read(n))
    with zipfile.ZipFile(out / "engine.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((ROOT / "backend").rglob("*.py")):
            if p.name not in SKIP:
                z.write(p, p.relative_to(ROOT).as_posix())
        z.writestr("httpx.py", (HERE / "httpx_stub.py").read_text())
    h = hashlib.sha256()
    for p in sorted(out.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(out).as_posix().encode() + (p.read_bytes() if p.suffix != ".zip" else b""))
    for z in ("engine.zip", "wheels.zip"):                      # contents, not zip timestamps
        with zipfile.ZipFile(out / z) as s:
            h.update("".join(f"{i.filename}{i.CRC}" for i in s.infolist()).encode())
    (out / "sw.js").write_text((HERE / "sw.js").read_text().replace("__BUILD__", h.hexdigest()[:12]))
    (out / ".nojekyll").write_text("")
    print("built", out, f"{sum(p.stat().st_size for p in out.rglob('*') if p.is_file()) / 1e6:.1f} MB")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "site").resolve())
