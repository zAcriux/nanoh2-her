"""Empaqueta solo los archivos de entrega, excluyendo Git y cachés."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist" / "NanoH2_Ru_Pt.zip"
SOURCE_DIRS = ["nanoh2", "data", "docs", "tests", "reports", "scripts", "launcher"]
FILES = ["README.md", "requirements.txt", "config.json", "ejecutar.ps1", ".gitignore", "ver_modelo.py", "ver_modelo.ps1", "ABRIR_NANOH2.txt"]


def main():
    files = [ROOT / name for name in FILES]
    for name in SOURCE_DIRS + ["runs/demo_validada"]:
        files.extend(p for p in (ROOT / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    OUTPUT.parent.mkdir(exist_ok=True)
    with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            archive.write(path, Path("NanoH2_Ru_Pt") / path.relative_to(ROOT))
    with ZipFile(OUTPUT) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Falló la comprobación de integridad del ZIP.")
        print(f"Paquete: {OUTPUT}\nArchivos: {len(archive.namelist())}\nBytes: {OUTPUT.stat().st_size}")


if __name__ == "__main__":
    main()
