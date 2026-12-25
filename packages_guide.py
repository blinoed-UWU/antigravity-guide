"""Self-contained browser packages, built exclusively from the public source tree."""
import base64
import io
import json
import re
from html import escape
from zipfile import ZIP_STORED, ZipFile, ZipInfo

MARKET = {"android-cli-plugin", "chrome-devtools-plugin", "gcalendar", "gdrive",
          "gmail", "google-antigravity-sdk", "google_maps_platform", "figma"}
COMMUNITY = "https://github.com/WhiteBr1ck/agy-powertools/releases/tag/v2.20.23"
WORKBENCH = "local-workbench"


def archive(name, files):
    stream = io.BytesIO()
    with ZipFile(stream, "w") as bundle:
        for path, body in sorted(files.items()):
            info = ZipInfo(f"{name}/{path}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, body.encode("utf-8"), compress_type=ZIP_STORED)
    return base64.b64encode(stream.getvalue()).decode("ascii")


def build_packages(data, src):
    if set(data["plugins"]) != MARKET | {WORKBENCH, "agy-powertools"}:
        raise ValueError("Check plugin sources")
    recipes = {}
    for line in (src / "recipes.txt").read_text(encoding="utf-8").splitlines():
        key, trigger, steps = line.split("|")
        if key in recipes or len(steps) < 100:
            raise ValueError(key)
        recipes[key] = (trigger, steps)
    packages = {}
    for group in data["groups"]:
        for item in group["items"]:
            if item.get("plugin"):
                continue
            key = item["id"]
            trigger, steps = recipes.pop(key)
            description = json.dumps(trigger + ".", ensure_ascii=False)
            lines = "\n".join(f"{n}. {s.rstrip('.')}." for n, s in
                              enumerate(steps.split(". "), 1))
            content = (f"---\nname: {key}\ndescription: {description}\n---\n\n"
                       f"# {item['title']}\n\n{lines}\n\n"
                       "## Пример обращения\n\n"
                       f"> {item['example']}\n\n"
                       "Применяй шаги к фактической задаче пользователя. Образец выше "
                       "иллюстрирует вызов. Укажи, что удалось проверить и какие ограничения остались.\n")
            packages[key] = {"SKILL.md": content}
    if recipes:
        raise ValueError("Unexpected recipes")
    folder = src / WORKBENCH
    files = {}
    for file in sorted(folder.rglob("*")):
        path = file.relative_to(folder).as_posix()
        if file.is_symlink():
            raise ValueError(path)
        if file.is_dir() or "__pycache__" in file.parts:
            continue
        if not re.fullmatch(r"plugin\.json|assets/logo\.svg|skills/[a-z-]+/(SKILL\.md|scripts/[a-z_]+\.py)", path):
            raise ValueError(path)
        files[path] = file.read_text(encoding="utf-8")
    if json.loads(files["plugin.json"])["name"] != WORKBENCH:
        raise ValueError("Check local plugin ID")
    packages[WORKBENCH] = files
    return {key: {"files": files, "zip": archive(key, files)} for key, files in packages.items()}


def controls(key, plugin=False):
    kind = "plugin" if plugin else "skill"
    label = "Установить плагин" if plugin else "Установить навык"
    local = f'antigravity-guide://install/{kind}/{key}'
    if key in MARKET:
        url = f"antigravity://plugin/{key}"
        if key == "figma":
            url += "?marketplace=antigravity-plugins-partners"
        action = f'<a class="install" href="{escape(url)}">Открыть в Antigravity</a>'
        more = "Подтверди установку в магазине."
    elif key == "agy-powertools":
        action = f'<a class="install" href="{COMMUNITY}" rel="noreferrer">К релизу на GitHub ↗</a>'
        more = "Сторонний плагин. Проверь код и разрешения."
    else:
        folder = "plugins" if plugin else "skills"
        action = (f'<button type="button" class="install write">{label}</button>'
                  '<button type="button" class="inline zip">Скачать ZIP</button>')
        source = "Local Workbench · 7 навыков" if plugin else "Версия справочника"
        more = f'{source} · <code>~/.gemini/config/{folder}</code>'
    return f'''<div class="installer has-js" data-package="{key}" data-kind="{kind}">
  <div class="online">{action}<small>{more}</small></div>
  <div class="local" hidden><a class="install" href="{local}">{label}</a><small>Из локальной копии · {key}</small></div>
  <a class="how" href="#install" aria-label="Как установить {key}">Как установить</a>
  <div class="install-note" role="status"></div>
</div>'''
