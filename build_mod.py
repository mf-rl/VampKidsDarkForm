"""Build dist/VampKidsDarkForm.ts4script (game bytecode needs Python 3.7)."""
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src" / "vamp_kids_dark_form"
DIST = ROOT / "dist"
TARGET = DIST / "VampKidsDarkForm.ts4script"
COMPILE = "import py_compile,sys;py_compile.compile(sys.argv[1],cfile=sys.argv[2],doraise=True)"


def main():
    if not shutil.which("py"):
        raise SystemExit("Python launcher not found. Install Python 3.7 and rerun.")
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vkdf-") as tmp, ZipFile(str(TARGET), "w", ZIP_STORED) as archive:
        for source in sorted(SOURCE.glob("*.py")):
            compiled = Path(tmp) / (source.stem + ".pyc")
            subprocess.run(["py", "-3.7", "-c", COMPILE, str(source), str(compiled)], check=True)
            archive.write(str(compiled), "vamp_kids_dark_form/{}.pyc".format(source.stem))
    print("built", TARGET)


if __name__ == "__main__":
    main()
