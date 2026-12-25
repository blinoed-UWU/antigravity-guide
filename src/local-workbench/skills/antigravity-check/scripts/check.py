#!/usr/bin/env python3
"""Read-only inventory of standard local Antigravity folders. No tool execution."""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Requires Python 3.11+ and PyYAML")


class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently accepting the last value."""

    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise ValueError("Invalid or repeated YAML key")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def check(root):
    errors = []
    warnings = []
    names = {}
    versions = {}
    tools = {}
    stats = {
        "personal": 0,
        "plugin_skills": 0,
        "description_chars": 0,
        "plugin_binaries_verified": 0,
    }

    def mapping(value, label):
        if not isinstance(value, dict):
            errors.append(label + ": expected an object")
            return {}
        return value

    def read_obj(path, required=True):
        if not required and not path.exists():
            return {}
        try:
            if not path.is_file() or path.stat().st_size > 8 * 1024**2:
                raise ValueError()
            value = json.loads(
                path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_pairs
            )
            if isinstance(value, dict):
                return value
        except (ValueError, OSError):
            pass
        errors.append(f"{path.name}: missing or invalid JSON")
        return {}

    def skill(p, source=None):
        label = f"{source or 'personal'}/{p.parent.name}"
        try:
            if not p.is_file() or p.stat().st_size > 4 * 1024**2:
                raise ValueError()
            text = p.read_text(encoding="utf-8-sig")
            front = re.match(r"\A---\s*\n(.*?)(?:\n---[ \t]*\n)", text, re.DOTALL)
            if not front:
                raise ValueError()
            f = yaml.load(front[1], Loader=UniqueLoader)
            n = f.get("name", p.parent.name)
            if "name" not in f:
                warnings.append(f"{label}: implicit name from folder")
            d = f["description"]
            if (
                not isinstance(n, str)
                or not n.strip()
                or not isinstance(d, str)
                or not d.strip()
                or not isinstance(f.get("metadata", {}), dict)
                or not isinstance(f.get("compatibility", ""), str)
                or not isinstance(f.get("disable-slash-command", False), bool)
                or not isinstance(f.get("disable-model-invocation", False), bool)
            ):
                raise ValueError()
            body = text[front.end() :].strip()
            if not body:
                raise ValueError()
        except (
            KeyError,
            ValueError,
            OSError,
            TypeError,
            yaml.YAMLError,
            RecursionError,
            AttributeError,
        ):
            errors.append(f"{label}: invalid skill header or empty body")
            return
        if f.get("disable-slash-command") and f.get("disable-model-invocation"):
            warnings.append(f"{label}: automatic and slash invocation disabled")
        if n in names:
            warnings.append(f"{label}: same name as {names[n]}")
        names[n] = label
        if not source and (
            n != p.parent.name
            or len(n) > 64
            or not re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", n)
        ):
            warnings.append(f"{label}: check name and directory")
        if len(d) > 1024:
            warnings.append(f"{label}: description over 1024 characters")
        if len(body.encode()) > 24000 or len(text.splitlines()) > 800:
            warnings.append(
                f"{source or 'personal'}/{n} — при использовании дочитать файл целиком"
            )
        stats["plugin_skills" if source else "personal"] += 1
        stats["description_chars"] += len(d)

    if not (root / "skills").is_dir():
        errors.append("missing personal skills directory")
    for p in sorted((root / "skills").glob("*/SKILL.md")):
        skill(p)
    for f in ("skills.json", "plugins.json"):
        data = read_obj(root / f, False)
        if data.get("entries") or data.get("inherits"):
            warnings.append(f"{f}: additional paths outside this scan")
    settings = read_obj(root / "config.json", False)
    configured = settings.get("plugins", {})
    if not isinstance(configured, dict):
        errors.append("invalid plugin settings")
        configured = {}
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(
        platform.machine(), platform.machine()
    )
    for directory in sorted((root / "plugins").glob("*")):
        if not directory.is_dir() or directory.name.startswith("."):
            continue
        p = directory / "plugin.json"
        if not p.exists() and (directory / ".antigravity-plugin/plugin.json").exists():
            p = directory / ".antigravity-plugin/plugin.json"
        meta = read_obj(p)
        n = meta.get("name")
        if not isinstance(n, str) or not n:
            errors.append(directory.name + ": missing plugin name")
            continue
        if n in versions:
            errors.append(f"{n}: duplicate plugin name")
        opt = mapping(configured.get(n, {}), n + ": plugin settings")
        if not isinstance(opt.get("enabled", True), bool):
            errors.append(n + ": invalid enabled flag")
        installed = mapping(opt.get("installedFrom", {}), n + ": installedFrom")
        version = meta.get("version", "?")
        versions[n] = {
            "version": version,
            "enabled": opt.get("enabled", True) is not False,
        }
        if installed.get("version", version) != version:
            warnings.append(n + ": different version in marketplace record")
        if not versions[n]["enabled"]:
            continue
        if (directory / "skills/SKILL.md").is_file():
            skill(directory / "skills/SKILL.md", n)
        for f in sorted(directory.glob("skills/*/SKILL.md")):
            skill(f, n)
        if (directory / "hooks.json").exists():
            versions[n]["hooks_declared"] = True
        bins = mapping(
            read_obj(directory / "binaries.json", False).get("binaries", {}),
            n + ": binaries",
        )
        for key, by_platform in bins.items():
            if not all(re.fullmatch(r"[\w-]+", v) for v in (n, key)):
                warnings.append(n + ": check binary name")
                continue
            platforms = mapping(by_platform, n + ": binary platforms")
            expected = mapping(
                platforms.get(sys.platform + "_" + arch, {}), n + ": binary manifest"
            ).get("sha256")
            path = root.parent / "antigravity/plugin_bin" / n / key
            if not expected:
                continue
            if not path.is_file() or path.is_symlink() or not os.access(path, os.X_OK):
                warnings.append(n + ": local binary not present or not executable")
                continue
            try:
                with path.open("rb") as f:
                    actual = hashlib.file_digest(f, "sha256").hexdigest()
            except OSError:
                errors.append(n + ": binary not readable")
                continue
            if expected != actual:
                errors.append(n + ": binary hash mismatch")
            else:
                stats["plugin_binaries_verified"] += 1
    for name in configured:
        if name not in versions:
            warnings.append(name + ": settings without a local plugin folder")
    servers = mapping(
        read_obj(root / "mcp_config.json", False).get("mcpServers", {}), "mcpServers"
    )
    stats["standalone_mcp_entries"] = len(servers)
    for n, opt in servers.items():
        opt = mapping(opt, "MCP server entry")
        cmd = opt.get("command")
        if cmd is not None and (
            not isinstance(cmd, str) or not cmd.strip() or "\0" in cmd
        ):
            errors.append("MCP entry: invalid command")
            continue
        if (
            cmd
            and not opt.get("disabled")
            and not shutil.which(os.path.expanduser(cmd))
        ):
            warnings.append(n + ": MCP launcher not resolved")
    for tool in (
        "node",
        "ffmpeg",
        "ffprobe",
        "tesseract",
        "soffice",
        "pdftoppm",
        "chromium",
    ):
        tools[tool] = shutil.which(tool) is not None
    for n, ok in tools.items():
        if not ok:
            warnings.append("tool missing: " + n)
    for folder in (root / "skills", root / "plugins"):
        if folder.is_dir() and folder.stat().st_mode & 0o022:
            warnings.append(folder.name + ": group or other users can write")
    if not (root / "GEMINI.md").is_file():
        warnings.append("no GEMINI.md in config")
    stats["plugins"] = len(versions)
    warnings.sort()
    return {
        "counts": stats,
        "plugins": versions,
        "tools": tools,
        "errors": errors,
        "warnings": warnings,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--config", type=Path, default=Path.home() / ".gemini/config")
    a = parser.parse_args()
    try:
        result = check(a.config)
    except Exception as e:  # noqa: BLE001 - configuration exceptions may contain credentials
        message = (
            "Cannot validate configuration. Check manifest structure and permissions. "
            + type(e).__name__
        )
        if a.json:
            print(
                json.dumps(
                    {
                        "errors": [message],
                        "warnings": [],
                        "counts": {},
                        "plugins": {},
                        "tools": {},
                    }
                )
            )
            sys.exit(1)
        sys.exit(message)
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        n = result["counts"]
        print(
            "Личные навыки —",
            n["personal"],
            "| Плагины —",
            n["plugins"],
            "| Навыки плагинов —",
            n["plugin_skills"],
        )
        print(
            "Сверено бинарников —",
            n["plugin_binaries_verified"],
            "| Отдельные записи MCP —",
            n["standalone_mcp_entries"],
        )
        print(
            "Ошибки —",
            len(result["errors"]),
            "| Предупреждения —",
            len(result["warnings"]),
        )
        for key in ["errors", "warnings"]:
            for msg in result[key]:
                print("-", msg)
    sys.exit(int(bool(result["errors"])))


if __name__ == "__main__":
    main()
