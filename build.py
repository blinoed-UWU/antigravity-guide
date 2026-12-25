"""Build the standalone guide from the public catalog. Uses only Python's standard library."""

import json
import re
from collections import Counter
from html import escape
from pathlib import Path

from packages_guide import build_packages, controls

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUTPUT = ROOT / "docs" / "index.html"
BASE_URL = "https://blinoed-uwu.github.io/antigravity-guide/"


def read(name):
    return (SRC / name).read_text(encoding="utf-8").strip()


def slug(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value):
        raise ValueError(f"Invalid identifier {value!r}")
    return value


def plural(n, forms=("навык", "навыка", "навыков")):
    digit = n % 10
    if 11 <= n % 100 <= 14:
        return forms[2]
    return forms[0] if digit == 1 else forms[1] if 2 <= digit <= 4 else forms[2]


def icon(name):
    return f'<svg class="icon" aria-hidden="true"><use href="#{name}"/></svg>'


def copy_button(mode, key, label, title):
    css = "primary" if mode == "plain" else "inline"
    marker = icon("copy") if mode == "plain" else ""
    target = f"s-{key}" if mode == "link" else f"p-{key}"
    return (
        f'<button class="copy {css} has-js" type="button" data-target="{target}" data-mode="{mode}">'
        f'{marker}<span>{label}</span><span class="sr"> · {title}</span></button>'
    )


def skill(item, num, category, plugins, first):
    key = slug(item["id"])
    title = escape(item["title"])
    example = escape(item["example"])
    owner = item.get("plugin", "")
    source = escape(plugins[owner]["title"]) if owner else "Отдельный навык"
    flag = '<span class="new">Авторский</span>' if owner == "local-workbench" else ""
    opened = " open" if first else ""
    return f'''<details class="skill" id="s-{key}" data-id="{key}" data-owner="{owner}" data-group="{num}"{opened}>
  <summary><span class="indic">{icon("plus")}</span><span class="sname"><span class="skill-title">{title}</span> <code>/{key}</code></span>{flag}</summary>
  <div class="detail">
    <div class="origin"><span>{escape(category)}</span><span aria-hidden="true">·</span><span>{source}</span></div>
    <p class="prompt" id="p-{key}"><span class="command">/{key}</span> <span class="plain">{example}</span></p>
    <div class="card-actions">
      {copy_button("plain", key, "Скопировать запрос", title)}
      {copy_button("command", key, "С командой", title)}
      {copy_button("link", key, "Ссылка", title)}
    </div>
    {controls(owner or key, bool(owner))}
    <code class="permalink" hidden>{BASE_URL}#s-{key}</code>
  </div>
</details>'''


def plugin(key, meta, names):
    title = escape(meta["title"])
    caption = f"{len(names)} {plural(len(names))}"
    links = " · ".join(f'<a href="#s-{name}">/{name}</a>' for name in names)
    return f'''<article class="plugin">
  <div class="plug-meta"><span class="plug-type">{escape(meta["category"])}</span><code>{key}</code></div>
  <h2>{title}</h2><p>{escape(meta["about"])}</p>
  <button type="button" data-plugin="{key}" class="inline has-js" aria-label="{caption} · {title}">{caption} {icon("arrow")}</button>
  {controls(key, True)}
  <noscript><small>{links}</small></noscript>
</article>'''


def make():
    data = json.loads(read("catalog.json"))
    groups, plugins = data["groups"], data["plugins"]
    categories = ["Все задачи"]
    by_plugin = {slug(key): [] for key in plugins}
    rows, seen = [], set()
    counts = Counter()

    for i, group in enumerate(groups, 1):
        category = group["title"]
        categories.append(category)
        for item in group["items"]:
            key = slug(item["id"])
            if key in seen or not item["example"].strip() or not item["title"].strip():
                raise ValueError(f"Duplicate or incomplete skill {key}")
            seen.add(key)
            if "plugin" in item:
                by_plugin[item["plugin"]].append(key)
            rows.append(skill(item, i, category, plugins, not rows))
            counts[i] += 1
    counts[0] = len(rows)

    rail, options = [], []
    for i, name in enumerate(categories):
        pressed = "true" if not i else "false"
        rail.append(
            f'<button type="button" class="cat" data-cat="{i}" aria-pressed="{pressed}">'
            f'<span>{escape(name)}</span><span class="num">{counts[i]}</span></button>'
        )
        options.append(f'<option value="{i}">{escape(name)} ({counts[i]})</option>')

    js_data = {
        "groups": categories,
        "packages": build_packages(data, SRC),
        "plugins": {key: obj["title"] for key, obj in plugins.items()},
    }
    linked = sum(map(len, by_plugin.values()))
    components = {
        "HELP": read("help.html"),
        "SKILLFORM": plural(len(rows)),
        "PLUGINFORM": plural(len(plugins), ("плагин", "плагина", "плагинов")),
        "LINKEDFORM": plural(linked),
        "LOGO": read("logo.svg"),
        "CSS": read("style.css"),
        "JS": read("app.js") + "\n" + read("install.js"),
        "COUNT": str(len(rows)),
        "PLUGCOUNT": str(len(plugins)),
        "PLUGSKILLS": str(linked),
        "RAIL": "\n".join(rail),
        "MOBILE": "\n".join(options),
        "SKILLS": "\n".join(rows),
        "PLUGINS": "\n".join(plugin(k, o, by_plugin[k]) for k, o in plugins.items()),
        "WORDS": json.dumps(js_data, ensure_ascii=False).replace("<", r"\u003c"),
    }
    template = read("template.html")
    if set(re.findall(r"__([A-Z]+)__", template)) != components.keys():
        raise ValueError("Check template placeholders")
    return re.sub(r"__([A-Z]+)__", lambda m: components[m[1]], template) + "\n"


if __name__ == "__main__":
    page = make()
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8")
    print("Built", OUTPUT.relative_to(ROOT))
