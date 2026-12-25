# Справочник навыков Antigravity

[Открыть справочник](https://blinoed-uwu.github.io/antigravity-guide/) · [Выбрать плагин](https://blinoed-uwu.github.io/antigravity-guide/#plugins) · [Как пользоваться](https://blinoed-uwu.github.io/antigravity-guide/#help)

В каталоге 133 примера запросов на русском языке. Найди задачу по описанию, программе или имени навыка. В карточке можно скопировать обычный текст, запрос с командой или прямую ссылку.

| Задача | Пример |
| --- | --- |
| Сверить две выгрузки заказов | [Сверка CSV, TSV и Excel](https://blinoed-uwu.github.io/antigravity-guide/#s-analyze-table) |
| Уменьшить размер ролика | [Видео и аудио](https://blinoed-uwu.github.io/antigravity-guide/#s-media-tools) |
| Найти причину сбоя | [Отладка](https://blinoed-uwu.github.io/antigravity-guide/#s-systematic-debugging) |
| Проверить веб-интерфейс с клавиатуры | [Доступность](https://blinoed-uwu.github.io/antigravity-guide/#s-accessibility) |

У каждого пользователя свой набор навыков. Если нужной команды нет в меню `/`, скопируй обычный текст и добавь к нему условия задачи. Сайт ничего не устанавливает и не подключается к Antigravity.

## Работа без интернета

Скачай [готовый HTML-файл](https://blinoed-uwu.github.io/antigravity-guide/index.html) через раздел «Как пользоваться» и открой его в браузере. Внутри уже есть все стили, сценарии и примеры. Поиск работает локально. Без JavaScript остаются доступны все карточки и поиск по странице через Ctrl + F.

## Изменить каталог

Отредактируй `src/catalog.json`. В каждом разделе укажи для нового навыка уникальный `id`, название `title` и пример `example`. Если навык относится к плагину, добавь поле `plugin` с его идентификатором. В `src/app.js` можно дополнить поисковые синонимы.

Для сборки и проверки достаточно Python 3.10 или новее со стандартной библиотекой.

```sh
python3 build.py
python3 -m unittest -v
```

Открой `docs/index.html` в браузере. GitHub Pages публикует каталог `docs` из ветки `main`. При переносе на другой адрес обнови ссылки на сайт в `build.py`, `src/template.html`, `src/help.html` и README.

Это независимый справочник. Официальная документация Google описывает [навыки](https://antigravity.google/docs/skills/), [плагины](https://antigravity.google/docs/plugins/) и [разрешения](https://antigravity.google/docs/permissions/).
