#!/usr/bin/env python3
"""Summarize duplicate content without following symbolic links or writing files."""

import argparse
import hashlib
import json
import os
import stat
from collections import Counter, defaultdict
from pathlib import Path


def identity(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def digest(path, stamp):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        if identity(os.fstat(fd)) != stamp:
            raise OSError("changed")
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
        if identity(os.fstat(fd)) != stamp:
            raise OSError("changed")
        return h.digest()


def inventory(root, paths):
    s = root.lstat()
    if not stat.S_ISDIR(s.st_mode):
        raise ValueError("Choose a directory, not a symlink.")
    skipped = Counter()
    by_size = defaultdict(list)
    seen = set()
    errors = []

    def failed(path):
        skipped["unreadable_or_changed"] += 1
        if paths and len(errors) < 20:
            try:
                errors.append(str(Path(path).relative_to(root)))
            except (TypeError, ValueError):
                pass

    for parent, dirs, files in os.walk(
        root, followlinks=False, onerror=lambda e: failed(e.filename)
    ):
        parent = Path(parent)
        dirs.sort()
        files.sort()
        dir_names = set(dirs)
        for name in dirs[:] + files:
            p = parent / name
            isdir = name in dir_names
            try:
                if name.startswith("."):
                    reason = "hidden"
                else:
                    t = p.lstat()
                    if stat.S_ISLNK(t.st_mode):
                        reason = "symlink"
                    elif t.st_dev != s.st_dev or (isdir and os.path.ismount(p)):
                        reason = "mount"
                    elif isdir and stat.S_ISDIR(t.st_mode):
                        continue
                    elif isdir or not stat.S_ISREG(t.st_mode):
                        reason = "special"
                    elif (t.st_dev, t.st_ino) in seen:
                        reason = "hardlink"
                    else:
                        seen.add((t.st_dev, t.st_ino))
                        by_size[t.st_size].append((p, identity(t)))
                        continue
                skipped[reason] += 1
            except OSError:
                failed(p)
            if isdir:
                dirs.remove(name)
    groups = []
    for size, items in by_size.items():
        if len(items) < 2:
            continue
        buckets = defaultdict(list)
        for p, stamp in items:
            try:
                buckets[digest(p, stamp)].append(str(p.relative_to(root)))
            except OSError:
                failed(p)
        for names in buckets.values():
            if len(names) < 2:
                continue
            g = {
                "size": size,
                "files": len(names),
                "redundant_bytes": size * (len(names) - 1),
            }
            if paths:
                g["paths"] = sorted(names)
            groups.append(g)
    groups.sort(key=lambda g: -g["redundant_bytes"])
    out = {
        "unique_inodes": len(seen),
        "duplicate_groups": len(groups),
        "redundant_bytes": sum(g["redundant_bytes"] for g in groups),
        "skipped": dict(skipped),
        "complete_within_scope": not skipped["unreadable_or_changed"],
    }
    if paths:
        out.update(groups=groups, errors=errors)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--paths", action="store_true")
    a = p.parse_args()
    try:
        result = inventory(a.directory, a.paths)
    except (OSError, ValueError):
        p.error("Choose an accessible, non-symlink directory.")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["complete_within_scope"] else 2)
