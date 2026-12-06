"""Prepara una lista explícita de archivos del proyecto para su publicación autorizada."""

import base64
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TEXT_EXTENSIONS = {".py", ".ps1", ".cs", ".json", ".md", ".csv", ".txt", ".svg"}
ROOT_FILES = [".gitignore", "ABRIR_NANOH2.txt", "README.md", "config.json", "ejecutar.ps1",
              "requirements.txt", "ver_modelo.py", "ver_modelo.ps1", "NanoH2.exe"]
SOURCE_FOLDERS = ["nanoh2", "launcher", "data", "docs", "tests", "scripts", "reports"]


def main():
    selected = [ROOT / name for name in ROOT_FILES]
    for folder in SOURCE_FOLDERS:
        selected.extend(p for p in (ROOT / folder).rglob("*") if p.is_file()
                        and "__pycache__" not in p.parts and "rendered" not in p.parts
                        and not p.name.startswith("_working"))
    entries = []
    for path in sorted(set(selected)):
        relative = path.relative_to(ROOT).as_posix()
        raw = path.read_bytes()
        text_file = path.suffix.lower() in TEXT_EXTENSIONS or path.name == ".gitignore"
        entries.append({"path": relative, "encoding": "utf-8" if text_file else "base64",
                        "content": raw.decode("utf-8-sig") if text_file else base64.b64encode(raw).decode("ascii"),
                        "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    temp = ROOT / "tmp" / "github"
    temp.mkdir(parents=True, exist_ok=True)
    (temp / "upload_manifest.json").write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    summary = [{k: row[k] for k in ["path", "encoding", "size", "sha256"]} for row in entries]
    (temp / "upload_inventory.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    for row in summary:
        assert not any(p in row["path"] for p in [".git/", ".runtime/", "python-runtime.txt", "rendered/", "ver_modelo_error"])
    print(json.dumps({"files": len(entries), "binary_files": sum(e["encoding"] == "base64" for e in entries),
                      "bytes": sum(e["size"] for e in entries)}, indent=2))


if __name__ == "__main__":
    main()
