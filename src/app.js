"use strict";
(() => {
  const $ = (s) => document.querySelector(s),
    $$ = (s) => [...document.querySelectorAll(s)];
  const cfg = JSON.parse($("#data").textContent);
  const search = $("#query"),
    src = $("#source"),
    mobile = $("#mobilecat"),
    rail = $$(".cat");
  const aliases = {
    "antigravity-check":
      "проверить настройку навыки плагины проблемы антиматерия антигравити антигравитация скиллы скилы зависимости диагностика исправность установка плагины mcp health",
    "analyze-table":
      "сверить excel сравнить эксель эксэль таблицы объединить сравнение таблиц сверка сумм заказы строки выборка отчёт статистика повторы данные расчёт дубли csv tsv xlsx выгрузки",
    "organize-files":
      "найти удалить дубли одинаковые файлы копии дубликаты сортировка разобрать папку навести порядок переименовать очистить диск освободить место",
    "meeting-notes":
      "сделать конспект протокол заметки итоги созвона стенограмма транскрипт встреча беседа переписка письма резюме саммари задачи",
    "translate-localize":
      "перевести переведи перевод английский русский локализация на английский язык текст сайт интерфейс i18n l10n",
    "media-tools":
      "сжать видео уменьшить размер видео конвертировать перекодировать извлечь звук музыку вырезать обрезать клип mp3 mp4 mov wav mkv webm ffmpeg аудио медиа файл из видео в",
    "linux-diagnostics":
      "линукс не запускается посмотреть системные логи компьютер тормозит память место на диске проблема arch linux kde терминал меню запуск",
    "research-ops":
      "поиск искать найти информацию интернет исследование источники сравнить цены тарифы выбор проверить факт обзор рынок web research",
    humanizer:
      "переписать улучшить текст написать редактировать исправить стиль ошибки убрать ии сделать живой человеческий рерайт",
    pdf: "прочитать создать отсканировать скан распознать извлечь текст пдф пдфку картинки русский ocr",
    xlsx: "эксель эксэль сделать таблицу построить график диаграмму пересчитать формулы создать книгу расчёт отчёт",
    docx: "сделать документ ворд резюме создать шаблон word договор",
    pptx: "сделать презентацию создать презентацию собрать презентацию поверпоинт сделать слайды создать powerpoint доклад отчёт",
    "frontend-slides":
      "сделать слайды для браузера презентация html слайды веб",
    gmail:
      "почта почту имейл найти письмо ответ написать черновик почтовый гугл",
    gcalendar: "план расписание календарь встреча найти время гугл",
    gdrive: "документы файлы гугл диск google drive",
    "frontend-design":
      "сделать сайт создать сайт собрать сайт сверстать сайт разработать сайт сделать лендинг страницу визитку веб дизайн интернет магазин интерфейс landing page html",
    "ui-ux-pro-max":
      "подобрать палитру цвета шрифты цветовая схема стиль дизайн сайта",
    impeccable: "улучшить переделать дизайн сайта интерфейса редизайн сайт",
    accessibility:
      "доступность аудит wcag навигация клавиатура скринридер контраст",
    animate: "сделать анимацию переходы эффекты анимировать кнопка",
    "animation-performance": "тормозит лаги анимация fps плавность",
    remotion: "сделать ролик создать видео заставку анимацию рендер видео",
    "playwright-cli":
      "открыть браузер проверить протестировать сайт клики скриншот страницу форму скрин открыть страницу",
    "systematic-debugging":
      "найти ошибку исправить ошибку починить баг сбой отладка не работает падает сломан ошибка причину разобраться debug fix bug",
    "codebase-onboarding":
      "изучить понять разобраться проект код репозиторий структура запустить приложение",
    "performance-optimization":
      "ускорить медленно тормозит оптимизация скорость память измерить производительность",
    "terminal-ops":
      "команда терминал исправить сборку не собирается ошибка логи",
    "code-review-and-quality":
      "проверить код ревью качество ошибки провести code review",
    "security-review":
      "аудит проверка безопасности кода защита безопасность доступ",
    "docker-patterns": "контейнер докер образы сборка compose",
    "vps-connect": "сервер vps впс ssh подключиться хостинг удалённый",
    "skill-creator":
      "создать написать настроить новый навык скилл скил сделать скиллы плагины",
    "git-workflow": "гит merge rebase конфликты ветку изменения объединить",
    "github-ops": "гитхаб гитхабе пулл реквест проверить github pr ci",
    "writing-plans": "составить план задачи шаги поэтапный дорожная карта",
    brainstorming: "придумать идеи решение варианты брейншторм",
    "figma-design-to-code": "фигма сверстать макет сайт дизайн из фигмы в код",
    "figma-generate-design":
      "сделать создать дизайн макет фигма фигме интерфейс",
    "figma-generate-diagram": "схема блок схема диаграмма figjam фигма",
    "api-design": "спроектировать апи запросы rest сервер",
    "postgres-patterns": "база данных постгрес postgres",
    "sql-optimization": "ускорить запрос базу данных индекс медленно sql",
    "dart-flutter-patterns": "мобильное приложение телефон флаттер dart",
    "android-cli": "андроид приложение телефон установить сборка",
    "google-maps-platform": "гугл карта карты маршруты координаты",
    "branch-session":
      "разветвить чат ветка скопировать диалог продолжить ответ",
  };
  function norm(v) {
    return v
      .toLowerCase()
      .replaceAll("ё", "е")
      .replace(/[^a-zа-я0-9+#]+/gu, " ")
      .trim();
  }
  const forms = {
    сделай: "сделать",
    сделайте: "сделать",
    создай: "создать",
    собери: "собрать",
    нарисуй: "нарисовать",
    сравни: "сравнить",
    найди: "найти",
    исправь: "исправить",
    напиши: "написать",
    сожми: "сжать",
    проверь: "проверить",
    переведи: "перевести",
    разберись: "разобраться",
    сверь: "сверить",
  };
  function stem(w) {
    if (Object.hasOwn(forms, w)) w = forms[w];
    return w.length < 5
      ? w
      : w.replace(
          /(иями|ями|ыми|ами|ого|ение|ения|ению|ать|ять|ить|еть|ей|ую|ые|ом|ов|ия|ий|ой|ая|ет|ти|ли|ю|ы|я|а|и|у|е|о)$/u,
          "",
        );
  }
  const skip = new Set(
    "а и с из на к по от за как или в для без мне можешь хочу нужно надо про пожалуйста".split(
      " ",
    ),
  );
  const rows = $$(".skill").map((el, i) => {
    const { id, group, owner } = el.dataset;
    const title = norm(el.querySelector(".skill-title").textContent);
    const alias = norm(
      (aliases[id] || "") +
        (owner === "figma" ? " фигма фигме фигмы" : "") +
        (owner === "chrome-devtools-plugin" ? " хром браузер" : "") +
        (owner === "android-cli-plugin" ? " андроид" : "") +
        (owner === "local-workbench" ? " local workbench авторские" : "") +
        (owner === "" ? " отдельные" : ""),
    );
    const description = norm(
      [
        cfg.plugins[owner] || "",
        el.querySelector(".prompt").textContent,
        cfg.groups[Number(group)],
      ].join(" "),
    );
    const terms = (s) => norm(s).split(" ").map(stem).filter(Boolean);
    const result = {
      el,
      id,
      owner,
      group: +group,
      i,
      title,
      alias,
      main: terms(id + " " + title + " " + alias),
      more: terms(description),
      phrase: description,
    };
    function sync() {
      el.querySelector(".indic use").setAttribute(
        "href",
        el.open ? "#minus" : "#plus",
      );
    }
    el.addEventListener("toggle", sync);
    sync();
    return result;
  });
  for (const [id, title] of Object.entries(cfg.plugins)) {
    const opt = document.createElement("option");
    opt.value = id;
    opt.textContent = title;
    src.append(opt);
  }
  let category = 0,
    active = "",
    resultKeys = "";
  function score(row, q, tokens) {
    if (!q) return 0;
    if (row.id === q || norm(row.id) === q) return 10000;
    q = q
      .split(" ")
      .map((w) => (Object.hasOwn(forms, w) ? forms[w] : w))
      .join(" ");
    let val = row.title.includes(q)
      ? 450
      : row.alias.includes(q)
        ? 300
        : row.phrase.includes(q)
          ? 90
          : 0;
    const match = (s, w) => s === w || (w.length >= 3 && s.startsWith(w));
    for (const w of tokens) {
      if (row.main.includes(w)) val += 35;
      else if (row.main.some((s) => match(s, w))) val += 26;
      else if (row.more.some((s) => match(s, w))) val += 9;
      else return -1;
    }
    return val;
  }
  function matchSource(row) {
    switch (src.value) {
      case "all":
        return true;
      case "mine":
        return !row.owner;
      case "addons":
        return !!row.owner;
      case "new":
        return row.owner === "local-workbench";
      default:
        return src.value === row.owner;
    }
  }
  function filter(openFirst = true) {
    const q = norm(search.value),
      raw = q.split(" "),
      use = raw.filter((t) => t && !skip.has(t));
    const tokens = (use.length ? use : raw).map(stem);
    const tally = Array(cfg.groups.length).fill(0);
    const matches = [];
    const exact =
      search.value.trim().startsWith("/") &&
      rows.some((r) => "/" + r.id === search.value.trim().toLowerCase());
    for (const row of rows) {
      const relevance = score(row, q, tokens);
      let pass =
        matchSource(row) &&
        relevance >= 0 &&
        (!exact || "/" + row.id === search.value.trim().toLowerCase());
      if (pass) {
        tally[0]++;
        tally[row.group]++;
      }
      if (category && row.group !== category) pass = false;
      row.el.hidden = !pass;
      if (pass) matches.push({ row, relevance });
    }
    matches.sort((a, b) => b.relevance - a.relevance || a.row.i - b.row.i);
    const key = matches.map((a) => a.row.id).join("|");
    if (resultKeys !== key) {
      const frag = document.createDocumentFragment();
      for (const { row } of matches) frag.append(row.el);
      $("#results").append(frag);
      resultKeys = key;
    }
    if (openFirst) {
      for (const item of rows) item.el.open = matches[0]?.row === item;
    }
    rail.forEach((b, i) => {
      b.setAttribute("aria-pressed", String(i === category));
      b.querySelector(".num").textContent = tally[i];
      mobile.options[i].textContent = cfg.groups[i] + " (" + tally[i] + ")";
    });
    mobile.value = String(category);
    $("#none").hidden = matches.length !== 0;
    const changed = !!(q || category || src.value !== "all");
    $("#found").replaceChildren(
      document.createTextNode(changed ? "Найдено " : "Все навыки "),
    );
    const count = document.createElement("span");
    count.textContent = matches.length;
    $("#found").append(count);
    $("#filtered").hidden = !changed;
    const cond = [
      category ? cfg.groups[category] : "",
      src.value !== "all" ? src.selectedOptions[0].textContent : "",
      q ? "«" + search.value.trim() + "»" : "",
    ].filter(Boolean);
    $("#condition").textContent = cond.join(" · ");
    $("#clear").hidden = search.value.length === 0;
    $("#shortcut").hidden = !$("#clear").hidden;
  }
  function reset(focus = true, source = "all") {
    search.value = "";
    category = 0;
    src.value = source;
    filter();
    if (focus) search.focus();
  }
  rail.forEach((el, i) =>
    el.addEventListener("click", () => {
      category = i;
      filter();
      if ($("#found").getBoundingClientRect().top < 0)
        $("#found").scrollIntoView();
    }),
  );
  mobile.addEventListener("change", () => {
    category = +mobile.value;
    filter();
  });
  src.addEventListener("change", () => filter());
  search.addEventListener("input", () => filter());
  $("#clear").onclick = () => {
    search.value = "";
    filter();
    search.focus();
  };
  $("#reset").onclick = $("#restoreAll").onclick = () => reset();
  for (const el of $$(".suggestions button"))
    el.onclick = () => {
      category = 0;
      src.value = "all";
      search.value = el.textContent;
      filter();
      search.focus();
      search.select();
    };
  const views = $$(".view");
  const areas = ["start", "commands", "install", "access", "offline"];
  function route(focus = false) {
    const name = location.hash.slice(1);
    if ((name === "top" || name === "workarea") && active) return;
    const requested =
      name.startsWith("s-") && rows.find((r) => r.el.id === name);
    if (requested) {
      reset(false);
      for (const entry of rows) entry.el.open = entry === requested;
    }
    const page = areas.includes(name)
      ? "help"
      : views.some((v) => v.id === name)
        ? name
        : "skills";
    for (const el of views) {
      el.classList.toggle("active", el.id === page);
      el.hidden = el.id !== page;
    }
    for (const a of $$(".bar nav a")) {
      if (a.hash === "#" + page) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    active = page;
    const title = $("#" + page + " h1");
    document.title =
      "Antigravity · " +
      (page === "skills" ? "Справочник навыков" : title.textContent);
    if (requested) {
      if (focus)
        requested.el.querySelector("summary").focus({ preventScroll: true });
      requested.el.scrollIntoView();
      return;
    }
    const target = areas.includes(name) ? $("#" + name) : null;
    if (target) {
      if (focus) {
        target.setAttribute("tabindex", "-1");
        target.focus({ preventScroll: true });
      }
      target.scrollIntoView();
    } else {
      if (focus) title.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }
  window.addEventListener("hashchange", () => route(true));
  for (const a of $$(".bar a"))
    a.addEventListener("click", (e) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      if (location.hash === a.hash) {
        e.preventDefault();
        route(true);
      }
    });
  for (const b of $$("[data-plugin]"))
    b.onclick = () => {
      reset(false, b.dataset.plugin);
      location.hash = "skills";
    };
  $("#backtop").addEventListener("click", (e) => {
    e.preventDefault();
    window.scrollTo(0, 0);
    $(".brand").focus({ preventScroll: true });
  });
  document.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing) return;
    if (
      e.key === "/" &&
      !["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName) &&
      !e.target.isContentEditable
    ) {
      e.preventDefault();
      if (active !== "skills") {
        location.hash = "skills";
        route(false);
        setTimeout(() => {
          search.focus();
          search.select();
        }, 15);
      } else {
        search.focus();
        search.select();
      }
    }
    if (e.key === "Escape" && e.target === search) {
      e.preventDefault();
      if (search.value) {
        search.value = "";
        filter();
      } else {
        search.blur();
      }
    }
    if (e.key === "Enter" && e.target === search) {
      e.preventDefault();
      const first = $(".skill:not([hidden])");
      if (first) {
        first.open = true;
        first.querySelector("summary").focus();
      }
    }
  });
  function selectText(node) {
    const range = document.createRange();
    range.selectNodeContents(node);
    const sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }
  for (const button of $$(".copy")) {
    const lab = button.querySelector("span"),
      txt = lab.textContent,
      icon = button.querySelector("use");
    let timer;
    button.addEventListener("click", async () => {
      let p = document.getElementById(button.dataset.target);
      if (button.dataset.mode === "plain") p = p.querySelector(".plain");
      if (button.dataset.mode === "link") p = p.querySelector(".permalink");
      let ok = false;
      try {
        await navigator.clipboard.writeText(p.textContent.trim());
        ok = true;
      } catch {
        try {
          if (button.dataset.mode === "link") p.hidden = false;
          selectText(p);
          ok = document.execCommand("copy");
          if (ok) {
            getSelection().removeAllRanges();
            if (button.dataset.mode === "link") p.hidden = true;
          }
        } catch {}
      }
      const message = ok ? "Скопировано" : "Текст выделен. Нажми Ctrl + C";
      lab.textContent = message;
      icon?.setAttribute("href", ok ? "#checkmark" : "#copy");
      $("#status").textContent = message;
      clearTimeout(timer);
      timer = setTimeout(() => {
        lab.textContent = txt;
        icon?.setAttribute("href", "#copy");
        $("#status").textContent = "";
      }, 2600);
    });
  }
  filter(false);
  route();
})();
