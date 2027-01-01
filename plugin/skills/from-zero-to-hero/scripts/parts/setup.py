"""What this computer has, and what is missing for the files of the student. Installs nothing."""
import os
import shutil
import sys
from importlib import metadata
from pathlib import Path

TYPES = {  # file type: (Python packages, does it need Office or LibreOffice?)
    ".txt": ((), ""), ".md": ((), ""), ".csv": ((), ""),
    ".pdf": (("pypdfium2", "Pillow"), ""),
    ".jpg": (("Pillow",), ""), ".jpeg": (("Pillow",), ""), ".png": (("Pillow",), ""),
    ".docx": (("Pillow",), ""), ".doc": (("Pillow",), "Word"),
    ".xlsx": (("openpyxl",), ""), ".xls": (("openpyxl",), "Excel"),
    ".pptx": (("pypdfium2", "Pillow"), "PowerPoint"), ".ppt": (("pypdfium2", "Pillow"), "PowerPoint")}


def source_files(path):
    """Keep project-local agent files out of study material when scanning a folder."""
    if not path.is_dir():
        return [path]
    found = []
    for root, folders, names in os.walk(path):
        folders[:] = [name for name in folders if name.casefold() not in {".agents", ".claude"}]
        base = Path(root)
        found.extend(base / name for name in names if (base / name).is_file())
    return sorted(found)


def types_in(paths):
    """The file types in these files and folders: {".pdf": 3}. Others are counted, too."""
    out = {}
    for p in map(Path, paths):
        for f in source_files(p):
            if f.is_file() and not f.name.startswith((".", "~$")):
                out[f.suffix.lower()] = out.get(f.suffix.lower(), 0) + 1
    return out


def package(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def office():
    """The Office programs that Windows knows, without starting them."""
    if sys.platform != "win32":
        return []
    import winreg
    found = []
    for name in ("PowerPoint", "Excel", "Word"):
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, name + ".Application"))
            found.append(name)
        except OSError:
            pass
    return found


def libreoffice():
    places = [shutil.which("soffice"), r"C:\Program Files\LibreOffice\program\soffice.exe",
              "/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    return next((p for p in places if p and os.path.exists(p)), None)


def look(types):
    """(lines to show, packages to install, file types that cannot be read completely)"""
    known = {t: n for t, n in types.items() if t in TYPES}
    packages, programs = {}, {}
    for t in known or TYPES:
        for name in TYPES[t][0]:
            packages.setdefault(name, []).append(t)
        if TYPES[t][1]:
            programs.setdefault(TYPES[t][1], []).append(t)
    have, libre = office(), libreoffice()
    if have and programs:
        packages["pywin32"] = sorted(x for v in programs.values() for x in v)
    lines, missing, unread = [f"ok       Python {sys.version.split()[0]}"], [], []
    for name, used in packages.items():
        version = package(name)
        lines.append(f"{'ok      ' if version else 'missing '} {name}{' ' + version if version else ''}   (for {' '.join(used)})")
        if not version:
            missing.append(name)
    for name, used in programs.items():
        ok = name in have or libre
        with_ = "Microsoft Office" if name in have else "LibreOffice" if libre else "Office or LibreOffice"
        lines.append(f"{'ok      ' if ok else 'missing '} {with_}   ({name}: for {' '.join(used)})")
        if not ok:
            unread += used
    for t, n in sorted(types.items()):
        if t not in TYPES:
            lines.append(f"skipped  {n} file{'s' if n > 1 else ''} {t or 'without a type'}: not a type that the skill reads")
    return lines, missing, unread
