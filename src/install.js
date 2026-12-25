(() => {
  "use strict";
  const { packages } = JSON.parse(document.querySelector("#data").textContent);
  const method = document.querySelector("#method");
  const disconnect = document.querySelector("#disconnect");
  const panels = [...document.querySelectorAll(".installer")];
  const folders = new Map();
  const canWrite = window.isSecureContext && typeof window.showDirectoryPicker === "function";
  let busy = false;

  function forget() {
    folders.clear();
    disconnect.hidden = true;
  }
  function displayMode() {
    const local = method.value === "local";
    forget();
    for (const panel of panels) {
      panel.querySelector(".online").hidden = local;
      panel.querySelector(".local").hidden = !local;
      panel.querySelector(".install-note").textContent = "";
    }
  }
  disconnect.onclick = forget;
  method.onchange = () => {
    const url = new URL(location.href);
    if (method.value === "local") url.searchParams.set("mode", "local");
    else url.searchParams.delete("mode");
    try { history.replaceState(null, "", url); } catch {}
    displayMode();
  };

  function download(key) {
    const binary = atob(packages[key].zip);
    const bytes = Uint8Array.from(binary, (c) => c.charCodeAt(0));
    const blob = new Blob([bytes], {type: "application/zip"});
    const link = document.createElement("a");
    link.download = key + ".zip";
    link.href = URL.createObjectURL(blob);
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  }
  async function exists(folder, name, directory) {
    try {
      if (directory) await folder.getDirectoryHandle(name);
      else await folder.getFileHandle(name);
      return true;
    } catch (error) {
      if (error.name === "TypeMismatchError") return true;
      if (error.name === "NotFoundError") return false;
      throw error;
    }
  }
  async function save(folder, path, text) {
    const parts = path.split("/");
    if (parts.some((s) => !/^[a-zA-Z0-9_-]+(?:\.[a-z]+)?$/.test(s))) {
      throw new Error("Invalid package");
    }
    const filename = parts.pop();
    for (const part of parts) {
      folder = await folder.getDirectoryHandle(part, {create: true});
    }
    if (await exists(folder, filename, false)) throw new Error("File conflict");
    const file = await folder.getFileHandle(filename, {create: true});
    if ((await file.getFile()).size) throw new Error("File conflict");
    const writer = await file.createWritable({mode: "exclusive"});
    try {
      await writer.write(text);
      await writer.close();
    } catch (error) {
      await writer.abort().catch(() => {});
      throw error;
    }
    if ((await (await file.getFile()).text()) !== text) throw new Error("Write failed");
  }
  async function install(panel) {
    const {package: key, kind} = panel.dataset;
    const note = panel.querySelector(".install-note");
    const name = kind + "s";
    const marker = kind === "skill" ? "SKILL.md" : "plugin.json";
    if (busy) {
      note.textContent = "Дождись завершения текущей установки.";
      return;
    }
    let started = false;
    busy = true;
    method.disabled = disconnect.disabled = true;
    try {
      let root = folders.get(name);
      if (!root) {
        note.textContent = "Выбери папку ~/.gemini/config/" + name;
        root = await window.showDirectoryPicker({id: "ag-" + name, mode: "readwrite"});
        if (root.name !== name) {
          note.textContent = "Нужна папка «" + name + "». Файлы не изменены.";
          return;
        }
        folders.set(name, root);
        disconnect.hidden = false;
      }
      if (await exists(root, key, true)) {
        note.textContent = "Имя «" + key + "» уже занято. Файлы не изменены.";
        return;
      }
      note.textContent = "Устанавливаю " + key + "…";
      const folder = await root.getDirectoryHandle(key, {create: true});
      started = true;
      const files = packages[key].files;
      // Write the discovery marker only after all other files are verified.
      for (const [path, content] of Object.entries(files)) {
        if (path !== marker) await save(folder, path, content);
      }
      await save(folder, marker, files[marker]);
      note.textContent = "Установлено · " + key + ". Открой новый диалог в Antigravity.";
    } catch (error) {
      forget();
      note.textContent = started
        ? "Запись прервана. Проверь папку «" + key + "» перед повтором или скачай ZIP."
        : error.name === "AbortError"
          ? "Выбор папки отменён."
          : "Нет доступа к папке. Проверь разрешения или скачай ZIP.";
    } finally {
      method.disabled = disconnect.disabled = busy = false;
    }
  }
  for (const panel of panels) {
    const button = panel.querySelector(".write");
    if (button) {
      const zip = panel.querySelector(".zip");
      zip.onclick = () => download(panel.dataset.package);
      if (canWrite) button.onclick = () => install(panel);
      else {
        button.hidden = true;
        zip.className = "install zip";
      }
    }
    panel.querySelector(".local a").onclick = () => {
      panel.querySelector(".install-note").textContent =
        "Проверь окно или уведомление KDE. Если установщик не настроен, выбери «С сайта».";
    };
  }
  method.value = new URLSearchParams(location.search).get("mode") === "local" ? "local" : "web";
  displayMode();
})();
