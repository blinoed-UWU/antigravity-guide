"""Create a private offline copy of installed guide entries for the current KDE user."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import guide

MIME = "x-scheme-handler/antigravity-guide"
FILENAME = "antigravity-guide.desktop"


def snapshot(catalog, config, target):
    entries = [("plugin", key) for key in catalog["plugins"]]
    entries += [("skill", row["id"]) for group in catalog["groups"]
                for row in group["items"] if not row.get("plugin")]
    index = {}
    for kind, slug in entries:
        if not guide.URI.fullmatch(f"antigravity-guide://install/{kind}/{slug}"):
            raise ValueError("Invalid catalog ID")
        package = kind + "s/" + slug
        source = config / package
        if not (source / guide.MARKERS[kind]).is_file():
            continue
        if source.parent.is_symlink() or source.is_symlink():
            raise ValueError("Unsupported folder")
        dest = target / "packages" / package
        shutil.copytree(source, dest, symlinks=True,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        index[package] = guide.inventory(dest)
    if not index:
        raise ValueError("No matching installed entries")
    (target / "index.json").write_text(json.dumps(index), encoding="utf-8")
    return index


def main():
    os.umask(0o077)
    home = Path.home()
    if not re.fullmatch(r"/[a-zA-Z0-9_./-]+", str(home)):
        raise ValueError("Unsupported home path")
    data = home / ".local/share"
    app = data / "antigravity-guide"
    entry = data / "applications" / FILENAME
    if entry.exists() or subprocess.check_output(["xdg-mime", "query", "default", MIME]).strip():
        raise SystemExit("Handler already registered")
    for command in ("/usr/bin/kdialog", "/usr/bin/notify-send", "/usr/bin/python3"):
        if not os.access(command, os.X_OK):
            raise SystemExit(f"Missing {command}")
    catalog = json.loads((guide.BASE.parent / "src/catalog.json").read_text(encoding="utf-8"))
    app.mkdir(parents=True, exist_ok=False)
    index = snapshot(catalog, home / ".gemini/config", app)
    shutil.copyfile(guide.BASE / "guide.py", app / "guide.py")
    entry.parent.mkdir(parents=True, exist_ok=True)
    with entry.open("x", encoding="utf-8") as file:
        file.write(f"""[Desktop Entry]
Type=Application
Name=Antigravity Guide
NoDisplay=true
Terminal=false
Exec=/usr/bin/python3 -I -B {app}/guide.py %u
MimeType={MIME};
""")
    subprocess.run(["desktop-file-validate", entry], check=True)
    subprocess.run(["update-desktop-database", entry.parent], check=True)
    subprocess.run(["xdg-mime", "default", FILENAME, MIME], check=True)
    print("Saved packages:", len(index))


if __name__ == "__main__":
    main()
