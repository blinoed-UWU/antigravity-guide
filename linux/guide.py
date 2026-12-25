"""KDE offline package restore. URL input can only select a pre-approved local copy."""
import ctypes
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
URI = re.compile(r"antigravity-guide://install/(skill|plugin)/([a-z0-9][a-z0-9_-]{0,100})")
MARKERS = {"skill": "SKILL.md", "plugin": "plugin.json"}


def inventory(root):
    """Fingerprint ordinary files and their executable flags. Reject symlinks."""
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid source")
    result = {}
    for parent, directories, files in os.walk(root, onerror=fail):
        for name in directories + files:
            path = Path(parent, name)
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                continue
            if not stat.S_ISREG(mode):
                raise ValueError("Unsupported file")
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            result[str(path.relative_to(root))] = [digest, mode & 0o111]
    return result


def fail(error):
    raise error


def install(url, base, config, confirm):
    match = URI.fullmatch(url)
    if not match:
        raise ValueError("Invalid URL")
    kind, slug = match.groups()
    package = kind + "s/" + slug
    manifest = json.loads((base / "index.json").read_text(encoding="utf-8"))
    if package not in manifest:
        raise ValueError("Unknown ID")
    dest = config / package
    for folder in (config.parent, config, dest.parent):
        if folder.is_symlink() or not folder.is_dir() or folder.stat().st_uid != os.getuid():
            raise ValueError("Unsafe target")
    marker = MARKERS[kind]
    if os.path.lexists(dest):
        if dest.is_symlink() or (dest / marker).is_symlink() or not (dest / marker).is_file():
            raise ValueError("Target occupied")
        return f"{slug} уже есть в Antigravity. Файлы сохранены без изменений."
    src = base / "packages" / package
    expected = manifest[package]
    if marker not in expected or inventory(src) != expected:
        raise ValueError("Source unavailable")
    label = "навык" if kind == "skill" else "плагин"
    if not confirm(f"Установить {label} {slug} из локальной копии?\n\n{dest}\n\nПодтверждай только свой запрос."):
        return None
    with tempfile.TemporaryDirectory(dir=config, prefix=".guide-") as tmp:
        staged = Path(tmp, "package")
        shutil.copytree(src, staged, symlinks=True)
        if inventory(staged) != expected:
            raise ValueError("Integrity check failed")
        # Linux RENAME_NOREPLACE prevents overwriting even a concurrent install.
        rename = ctypes.CDLL(None, use_errno=True).renameat2
        rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
        if rename(-100, os.fsencode(staged), -100, os.fsencode(dest), 1):
            raise OSError("Install failed")
    return f"Установлено · {slug}. Открой новый диалог в Antigravity."


def dialog(option, message):
    return subprocess.run(["/usr/bin/kdialog", "--title", "Antigravity · Справочник",
                           option, message], check=False).returncode == 0


def main():
    if len(sys.argv) != 2 or not URI.fullmatch(sys.argv[1]):
        return 2
    os.umask(0o077)
    try:
        message = install(sys.argv[1], BASE, Path.home() / ".gemini/config",
                          lambda msg: dialog("--yesno", msg))
        if message:
            subprocess.run(["/usr/bin/notify-send", "--app-name=Antigravity",
                            "Справочник Antigravity", message], check=False)
    except (OSError, ValueError, TypeError):
        dialog("--error", "Установка остановлена. Проверь локальную копию и папку назначения.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
