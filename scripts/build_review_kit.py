"""Build the versioned, allowlisted review kit from a clean source checkout."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from imagetoolbox_mcp import __version__  # noqa: E402


def build():
    dest = ROOT / "dist"
    dest.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                "--no-deps",
                "--no-build-isolation",
                "--wheel-dir",
                tmp,
                ".",
            ],
            cwd=ROOT,
            check=True,
            env={**os.environ, "SOURCE_DATE_EPOCH": "1704067200"},
        )
        (wheel,) = Path(tmp).glob("*.whl")
        files = {wheel.name: wheel.read_bytes()}
    (dest / wheel.name).write_bytes(files[wheel.name])
    for name in [
        "README.md",
        "LICENSE",
        "docs/install-termux.md",
        "docs/clients.md",
        "docs/examples.md",
        "docs/errors.md",
        "docs/config-samples.md",
        f"docs/releases/assetproof-{__version__}.md",
        "demo/index.html",
        "demo/bench.js",
        "demo/style.css",
    ]:
        files[name] = (ROOT / name).read_bytes()
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()
    bundle = dest / f"AssetProof-Studio-{__version__}.zip"
    with ZipFile(bundle, "w") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name, (2024, 1, 1, 0, 0, 0)), data, ZIP_DEFLATED)
    for path in (bundle, dest / wheel.name):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)


if __name__ == "__main__":
    build()
