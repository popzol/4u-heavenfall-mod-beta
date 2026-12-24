// The page's part for the player's own songs, loaded when it is opened (page.js). The browser decodes each file, a worker
// makes the song (song_worker.js), and Python keeps the library and makes the zip (worker.js, SONGS). The library lives
// here only while the page is open: the zip is where the player keeps it.
import { MODES, RATE, interleaved } from "./song_kernel.js";

const TEXTS = {
  es: {
    needGame: "Elige primero tu juego (paso 1): los nombres se ajustan a su letra.",
    earlierHelp: "¿Ya tienes canciones en el mod? Abre antes el zip que descargaste aquí (o, juntos, songs.bin y las "
      + "canciones de la carpeta custom): el zip nuevo sustituye a la lista que haya en el juego.",
    earlier: "Abrir mis canciones",
    earlierOpening: "Abriendo tus canciones…",
    earlierGood: "✓ Canciones abiertas: {count}.",
    earlierLost: "✓ Canciones abiertas: {count}. No se han podido leer: {lost}.",
    earlierNone: "✗ Ahí no están tus canciones: elige el zip que descargaste aquí, o songs.bin junto con las canciones.",
    earlierFull: "✗ De las que habías hecho antes no caben estas, porque el máximo es {slots}: {names}. Siguen abajo, ya "
      + "convertidas: quita otras canciones y pulsa «Convertir».",
    earlierIndex: "✗ La lista de canciones (songs.bin) está dañada o es de otra versión.",
    pick: "Añadir canciones",
    title: "Título",
    loop: "Al terminar",
    whole: "Repetir la canción entera",
    auto: "Buscar dónde se repite sola",
    loopHelp: "Todas las canciones se repiten sin fin. La repetición automática sirve para música de videojuegos que ya "
      + "da la vuelta dentro del archivo; si no encuentra dónde, se repite entera.",
    inGame: "En el juego: {name}",
    inGameNumber: "En el juego: «Song» y su número (la letra del juego no tiene estos caracteres)",
    fellBack: "No se encontró dónde se repite: se repite entera.",
    megabytes: "{size} MB",
    remove: "Quitar",
    removeSure: "¿Quitar «{title}»? Las listas y los combates que la usaban se quedarán sin ella.",
    make: "Convertir",
    cancel: "Cancelar",
    reading: "{title}: leyendo el archivo… {seconds} s ({at} de {count})",
    making: "{title}: haciendo la canción… {seconds} s ({at} de {count})",
    cancelled: "Cancelado. Lo que ya estaba hecho sigue en la lista.",
    done: "✓ Canciones listas. Descarga el zip para llevarlas al juego.",
    someRefused: "Algunas canciones no se han podido añadir: mira el motivo en cada una.",
    full: "✗ No caben más canciones: el máximo es {slots}.",
    long: "✗ Dura demasiado: el máximo son {minutes} minutos.",
    silent: "✗ No se oye nada en este archivo.",
    short: "✗ Es demasiado corta: tiene que durar al menos {seconds} segundos.",
    undecodable: "✗ Tu navegador no puede leer este archivo como audio. Prueba con otro formato, como MP3 o WAV.",
    memory: "✗ Este dispositivo se ha quedado sin memoria. Cierra otras aplicaciones y vuelve a intentarlo.",
    failed: "✗ No se ha podido: {message}",
    waitBuild: "Espera a que termine de crearse el mod.",
    download: "Descargar {name} ({size} MB)",
    steps: [
      "Con el mod ya instalado, descarga este zip y descomprímelo. Dentro hay una carpeta <code>{title}</code>, con el "
        + "mismo nombre que la del mod.",
      "Muévela a <code>load/mods</code>, encima de la del mod, <strong>sin borrar la del mod</strong>: acepta combinar "
        + "las carpetas y reemplazar los archivos.",
      "Cierra el juego y vuelve a abrirlo: las canciones están en la caja de música.",
      "Guarda el zip. Para añadir o quitar canciones otro día, ábrelo aquí; y cuando actualices el mod, vuelve a "
        + "descomprimirlo encima del nuevo.",
    ],
  },
  en: {
    needGame: "Choose your game first (step 1): the names are fitted to its font.",
    earlierHelp: "Already have songs in the mod? First open the zip you downloaded here (or, together, songs.bin and the "
      + "songs in the custom folder): the new zip replaces the list in the game.",
    earlier: "Open my songs",
    earlierOpening: "Opening your songs…",
    earlierGood: "✓ Songs opened: {count}.",
    earlierLost: "✓ Songs opened: {count}. Could not be read: {lost}.",
    earlierNone: "✗ Your songs aren't there: choose the zip you downloaded here, or songs.bin together with the songs.",
    earlierFull: "✗ These, made before, do not fit, as {slots} is the most: {names}. They are still below, already "
      + "converted: remove other songs and press “Convert”.",
    earlierIndex: "✗ The songs' list (songs.bin) is damaged or from another version.",
    pick: "Add songs",
    title: "Title",
    loop: "When it ends",
    whole: "Repeat the whole song",
    auto: "Find where it repeats by itself",
    loopHelp: "Every song repeats forever. The automatic loop is for video game music that already goes round inside the "
      + "file; if it finds no place, the whole song repeats.",
    inGame: "In the game: {name}",
    inGameNumber: "In the game: “Song” and its number (the game's font lacks these characters)",
    fellBack: "No place where it repeats was found: the whole song repeats.",
    megabytes: "{size} MB",
    remove: "Remove",
    removeSure: "Remove “{title}”? The playlists and fights that used it will be left without it.",
    make: "Convert",
    cancel: "Cancel",
    reading: "{title}: reading the file… {seconds} s ({at} of {count})",
    making: "{title}: making the song… {seconds} s ({at} of {count})",
    cancelled: "Cancelled. What was already made is still in the list.",
    done: "✓ Songs ready. Download the zip to take them to the game.",
    someRefused: "Some songs could not be added: each one says why.",
    full: "✗ There is no room for more songs: {slots} at most.",
    long: "✗ It is too long: {minutes} minutes at most.",
    silent: "✗ Nothing can be heard in this file.",
    short: "✗ It is too short: it must last at least {seconds} seconds.",
    undecodable: "✗ Your browser can't read this file as audio. Try another format, such as MP3 or WAV.",
    memory: "✗ This device ran out of memory. Close other apps and try again.",
    failed: "✗ It could not be done: {message}",
    waitBuild: "Wait until the mod is made.",
    download: "Download {name} ({size} MB)",
    steps: [
      "With the mod already installed, download this zip and extract it. Inside is a folder <code>{title}</code>, named "
        + "like the mod's.",
      "Move it into <code>load/mods</code>, on top of the mod's, <strong>without deleting the mod's</strong>: accept "
        + "merging the folders and replacing the files.",
      "Close the game and open it again: the songs are in the Jukebox.",
      "Keep the zip. To add or remove songs another day, open it here; and when you update the mod, extract it again on "
        + "top of the new one.",
    ],
  },
};
const CANCELLED = Symbol("cancelled");
// A file may hold a song's loop twice, and the automatic loop keeps one: a longer one is refused before it is decoded
const MOST_PASSES = 2;
const LENGTH_WAIT = 5000;       // ms for the browser to tell a file's length; without it the song's maker tells

let host;                       // page.js: language(), game(), building(), ask(call, values), fill, element, changed()
let settings;                   // songs.json
const parts = {};               // the elements, by name
const songs = {
  state: "",                    // the library's list, Python's text; "" before the first song
  list: [],                     // its songs as shown: {slot, number, title, name, size}
  blobs: new Map(),             // each song's file, by number
  crcs: new Map(),
  views: new Map(),             // each song's row, by number
  fellBack: new Set(),          // the numbers of the songs whose loop was looked for and not found
  // the files not made yet: {file, title, mode, name, problem, message, view}; and the songs made that found no room in
  // the zip opened after them, with made: {blob, source, fellBack} and no file or mode
  waiting: [],
  making: null,                 // while making: {cancel, worker, timer, stage, row, at, count, began}
  opened: false,                // an earlier zip was opened: another would mix two lists
  zip: null,                    // {name, url, size}
  kept: true,                   // what is in the list was downloaded
  told: null,                   // the last message: {key, values, kind, place, more: {key, values} said after it}
  last: null,                   // the last song made, for the technical details
};

function text(key, values = {}) {
  return host.fill(TEXTS[host.language()][key], values);
}

function problemText(reason, message = "") {
  const [, seconds, shortest] = settings.limits;
  return text(reason in TEXTS.en ? reason : "failed", { slots: settings.slots, minutes: seconds / 60, seconds: shortest,
                                                         message: message || reason });
}

function tell(place, key, values = {}, kind = "", more = null) {
  songs.told = key && { place, key, values, kind, more };
  for (const name of ["status", "earlierStatus"]) {
    const told = songs.told?.place === name ? songs.told : null;
    const said = told ? [told, told.more].filter(Boolean) : [];
    parts[name].textContent = said.map((each) => text(each.key, each.values)).join(" ");
    parts[name].className = `status ${told?.kind ?? ""}`;
  }
}

// ---- the library ----------------------------------------------------------------------------------------------------

let turn = Promise.resolve();

// One change of the library after another: each starts from the list the one before left.
function change(call, values) {
  const done = turn.then(async () => {
    const result = await host.ask(call, { state: songs.state, ...values });
    if (result.state !== undefined) {
      songs.state = result.state;
      songs.kept = false;
    }
    return result;
  });
  turn = done.catch(() => {});
  return done;
}

let drawn = 0;

// The names as this game shows them, and the zip for it: made again after each change.
async function refresh() {
  const game = host.game();
  if (!game) return;
  const now = ++drawn;
  const font = game.mh4g ? "jpn" : "eur";
  const rows = [...songs.waiting];
  await turn;
  const { state } = songs;
  const named = await host.ask("names", { state, font, waiting: rows.map((row) => row.title) });
  if (now !== drawn) return;
  songs.list = named.songs;
  rows.forEach((row, at) => {
    row.name = named.waiting[at];
  });
  const packed = state ? await host.ask("pack", { state, font, title: game.title, crcs: songs.crcs, blobs: songs.blobs })
    : null;
  if (now !== drawn) return;
  if (songs.zip) URL.revokeObjectURL(songs.zip.url);
  songs.zip = packed && { name: packed.name, size: packed.blob.size, url: URL.createObjectURL(packed.blob) };
  draw();
}

function refreshed() {
  refresh().catch((error) => tell("status", "failed", { message: error.message }, "bad"));
}

async function keepSong(blob, title, source) {
  const result = await change("add", { song: blob, title, source });
  if (result.ok) {
    songs.blobs.set(result.number, blob);
    songs.crcs.set(result.number, result.crc);
  }
  return result;
}

// A song already made into the library: null, or why not.
async function keepRow(row, { blob, source, fellBack }) {
  const kept = await keepSong(blob, row.title, source);
  if (!kept.ok) return kept.reason;
  if (fellBack) songs.fellBack.add(kept.number);
  return null;
}

async function openEarlier(files) {
  tell("earlierStatus", "earlierOpening");
  songs.opened = true;                  // (the button waits)
  draw();
  let opened = false;
  let before = [];                      // the songs made before it was opened go after its own
  try {
    await turn;
    before = (songs.state ? JSON.parse(songs.state).songs : []).map(({ number, title, source }) => (
      { title, problem: null, made: { blob: songs.blobs.get(number), source, fellBack: songs.fellBack.has(number) } }));
    const result = await change("open", { files });
    if (!result.ok) {
      songs.opened = false;
      tell("earlierStatus", result.reason === "none" ? "earlierNone" : "earlierIndex", {}, "bad");
      draw();
      return;
    }
    opened = true;
    songs.blobs = result.blobs;
    songs.crcs = new Map(Object.entries(result.crcs).map(([number, crc]) => [Number(number), crc]));
    songs.kept = true;                  // the player has that zip
    songs.fellBack.clear();
    songs.views.clear();
    const count = songs.blobs.size;
    let problem = null;
    while (before.length && !problem) {
      problem = await keepRow(before[0], before[0].made);
      if (!problem) before.shift();
    }
    const names = before.map((row) => row.title).join(", ");
    for (const row of before) row.problem = problem;
    songs.waiting.unshift(...before.splice(0));
    tell("earlierStatus", result.lost ? "earlierLost" : "earlierGood", { count, lost: result.lost },
         names ? "bad" : "good", names ? { key: "earlierFull", values: { slots: settings.slots, names } } : null);
    await refresh();
  } catch (error) {
    songs.opened = opened;
    if (opened) songs.waiting.unshift(...before);       // what was not kept yet is not lost
    tell("earlierStatus", "failed", { message: error.message }, "bad");
    refreshed();
    draw();
  }
}

function removeSong(song) {
  if (!window.confirm(text("removeSure", { title: song.title }))) return;
  change("remove", { slot: song.slot }).then(() => {
    songs.blobs.delete(song.number);
    songs.crcs.delete(song.number);
    songs.views.delete(song.number);
  }).then(refreshed, (error) => tell("status", "failed", { message: error.message }, "bad"));
}

// ---- making the songs -----------------------------------------------------------------------------------------------

// A title in its room, without the half of a character the cut may leave.
function fitted(title) {
  return title.slice(0, settings.titleRoom).replace(/\p{Surrogate}/gu, "");
}

function titleOf(file) {
  return fitted(file.name.replace(/\.[^.]*$/, "") || file.name);
}

function addFiles(files) {
  const room = settings.slots - songs.list.length - songs.waiting.length;
  songs.waiting.push(...files.slice(0, Math.max(room, 0)).map((file) => (
    { file, title: titleOf(file), mode: "whole", name: undefined, problem: null })));
  tell("status", files.length > room ? "full" : null, { slots: settings.slots }, "bad");
  draw();
  refreshed();
}

// The file's length in seconds, without decoding it; 0 when the browser does not say.
function lengthOf(file) {
  const url = URL.createObjectURL(file);
  const player = new Audio();
  return new Promise((resolve) => {
    player.preload = "metadata";
    player.onloadedmetadata = () => resolve(Number.isFinite(player.duration) ? player.duration : 0);
    player.onerror = () => resolve(0);
    setTimeout(resolve, LENGTH_WAIT, 0);
    player.src = url;
  }).finally(() => {
    player.removeAttribute("src");
    URL.revokeObjectURL(url);
  });
}

// The file's audio as song.wasm reads it: {samples, channels}, or {reason}.
async function decoded(file) {
  if (await lengthOf(file) > MOST_PASSES * settings.limits[1]) return { reason: "long" };
  try {
    let audio = await new OfflineAudioContext(2, 1, RATE).decodeAudioData(await file.arrayBuffer());
    if (audio.numberOfChannels > 2) {           // the browser's own mix to stereo
      const mix = new OfflineAudioContext(2, audio.length, RATE);
      const source = mix.createBufferSource();
      source.buffer = audio;
      source.connect(mix.destination);
      source.start();
      audio = await mix.startRendering();
    }
    const channels = Array.from({ length: audio.numberOfChannels }, (_, at) => audio.getChannelData(at));
    return { samples: interleaved(channels), channels: channels.length };
  } catch (error) {
    return { reason: error instanceof RangeError ? "memory" : "undecodable" };
  }
}

function madeByWorker(making, { samples, channels }, mode) {
  return new Promise((resolve, reject) => {
    making.worker = new Worker("song_worker.js", { type: "module" });
    making.worker.onmessage = ({ data }) => (data.error ? reject(new Error(data.error)) : resolve(data.result));
    making.worker.onerror = (event) => reject(new Error(event.message || "song_worker.js"));
    making.worker.postMessage({ kernel: settings.kernel, settings, samples, channels, mode }, [samples.buffer]);
  }).finally(() => {
    making.worker.terminate();
    making.worker = null;
  });
}

// A file's song, as keepRow takes it, or {reason}.
async function madeOf(making, row) {
  const step = (stage) => {
    Object.assign(making, { stage, began: performance.now() });
    showMaking();
  };
  step("reading");
  const audio = await Promise.race([decoded(row.file), making.stopped]);
  if (audio.reason) return audio;
  step("making");
  const began = performance.now();
  const made = await Promise.race([madeByWorker(making, audio, row.mode), making.stopped]);
  if (!made.ok) return made;
  songs.last = { seconds: (performance.now() - began) / 1000, size: made.bytes.length };
  return { blob: new Blob([made.bytes]), source: row.file.name, fellBack: made.fellBack };
}

async function makeRow(making, row) {
  const made = row.made ?? await madeOf(making, row);
  const problem = made.reason ?? await keepRow(row, made);
  if (!problem) songs.waiting.splice(songs.waiting.indexOf(row), 1);
  return problem;
}

function showMaking() {
  const { stage, row, at, count, began } = songs.making;
  const seconds = Math.round((performance.now() - began) / 1000);
  tell("status", stage, { title: row.title, seconds, at, count });
}

async function makeAll() {
  const rows = [...songs.waiting];
  const making = { cancel: null, worker: null, timer: null, stage: "reading", row: rows[0], at: 0, count: rows.length,
                   began: performance.now() };
  making.stopped = new Promise((_, reject) => {
    making.cancel = () => {
      making.worker?.terminate();
      reject(CANCELLED);
    };
  });
  making.stopped.catch(() => {});       // nobody may be waiting for it
  songs.making = making;
  making.timer = setInterval(showMaking, 1000);
  draw();
  host.changed();
  // a phone that sleeps may stop the page
  const lock = await navigator.wakeLock?.request("screen").catch(() => null);
  let end = "done";
  try {
    for (const row of rows) {
      Object.assign(making, { row, at: making.at + 1 });
      row.problem = null;
      try {
        row.problem = await makeRow(making, row);
      } catch (error) {
        if (error === CANCELLED) throw error;
        row.problem = "failed";
        row.message = error.message;
      }
      if (row.problem) end = "someRefused";
      else refreshed();
      draw();
    }
  } catch {
    end = "cancelled";
  }
  clearInterval(making.timer);
  lock?.release();
  songs.making = null;
  tell("status", end, {}, end === "done" ? "good" : end === "someRefused" ? "bad" : "");
  draw();
  host.changed();
}

// ---- drawing --------------------------------------------------------------------------------------------------------

// A row's elements stay the same ones while it is shown: what is being typed there is not lost when the rest changes.
function rowView({ retitle, remove, choose = null }) {
  const { element } = host;
  const view = {
    titleLabel: element("span"), title: element("input", { type: "text", maxLength: settings.titleRoom }),
    name: element("p", { className: "help" }), note: element("p", { className: "help" }),
    problem: element("p", { className: "status bad" }), remove: element("button", { type: "button", className: "quiet" }),
  };
  view.title.addEventListener("change", () => retitle(fitted(view.title.value).trim()));
  view.remove.addEventListener("click", remove);
  const rows = [element("label", { className: "field" }, view.titleLabel, view.title), view.name];
  if (choose) {
    view.loopLabel = element("span");
    view.loop = element("select", {}, ...Object.keys(MODES).map((mode) => element("option", { value: mode })));
    view.loop.addEventListener("change", () => choose(view.loop.value));
    rows.push(element("label", { className: "field" }, view.loopLabel, view.loop));
  }
  view.root = element("div", { className: "song" }, ...rows, view.note, view.problem, view.remove);
  return view;
}

function showRow(view, { title, name, mode = null, note = "", problem = "" }) {
  const making = Boolean(songs.making);
  view.titleLabel.textContent = text("title");
  if (document.activeElement !== view.title) view.title.value = title;
  // undefined: not known yet; "": nothing is left of the title in the game's font
  view.name.hidden = name === undefined;
  view.name.textContent = name ? text("inGame", { name }) : text("inGameNumber");
  view.note.hidden = !note;
  view.note.textContent = note;
  view.problem.hidden = !problem;
  view.problem.textContent = problem;
  view.remove.textContent = text("remove");
  if (mode !== null) {
    view.loopLabel.textContent = text("loop");
    view.loop.value = mode;
    for (const option of view.loop.options) option.textContent = text(option.value);
    view.loop.disabled = making;
  }
  view.title.disabled = making;
  view.remove.disabled = making;
  return view.root;
}

function waitingRow(row) {
  row.view ??= rowView({
    retitle: (title) => {
      row.title = title || (row.made ? row.title : titleOf(row.file));
      refreshed();
    },
    choose: row.made ? null : (mode) => {
      row.mode = mode;
    },
    remove: () => {
      songs.waiting.splice(songs.waiting.indexOf(row), 1);
      draw();
    },
  });
  return showRow(row.view, { ...row, problem: row.problem ? problemText(row.problem, row.message) : "" });
}

function songRow(song) {
  const { number, slot } = song;
  const now = () => songs.list.find((other) => other.number === number);
  if (!songs.views.has(number)) {
    songs.views.set(number, rowView({
      retitle: (title) => change("rename", { slot, title: title || now().title }).then(refreshed, refreshed),
      remove: () => removeSong(now()),
    }));
  }
  const size = text("megabytes", { size: (song.size / 1e6).toFixed(1) });
  return showRow(songs.views.get(number), { ...song, note: songs.fellBack.has(number) ? `${size}. ${text("fellBack")}`
    : size });
}

function showRows(parent, rows) {
  if (rows.length !== parent.children.length || rows.some((row, at) => row !== parent.children[at])) {
    parent.replaceChildren(...rows);
  }
}

// Everything as it stands now; called for each change here and by page.js for its own (the game, the language, a build).
export function draw() {
  const game = host.game();
  const making = Boolean(songs.making);
  const building = host.building();
  parts.needGame.hidden = Boolean(game);
  parts.body.hidden = !game;
  for (const [name, key] of [["needGame", "needGame"], ["earlierHelp", "earlierHelp"], ["earlierLabel", "earlier"],
                             ["pickLabel", "pick"], ["loopHelp", "loopHelp"], ["cancel", "cancel"],
                             ["waitBuild", "waitBuild"], ["make", "make"]]) {
    parts[name].textContent = text(key);
  }
  parts.earlier.hidden = songs.opened;
  parts.earlierInput.disabled = making || building;
  parts.pickInput.disabled = making;
  showRows(parts.list, songs.list.map(songRow));
  showRows(parts.waiting, songs.waiting.map(waitingRow));
  parts.loopHelp.hidden = !songs.waiting.length;
  parts.make.hidden = making || !songs.waiting.length;
  parts.make.disabled = building;
  parts.waitBuild.hidden = !building || !songs.waiting.length;
  parts.cancel.hidden = !making;
  parts.progress.hidden = !making;
  const { zip } = songs;
  parts.download.hidden = !zip || making;
  parts.steps.hidden = !zip || making;
  if (zip) {
    parts.download.href = zip.url;
    parts.download.setAttribute("download", zip.name);
    parts.download.textContent = text("download", { name: zip.name, size: Math.max(zip.size / 1e6, 0.1).toFixed(1) });
  }
  parts.steps.replaceChildren(...TEXTS[host.language()].steps.map((step) => (
    host.element("li", { innerHTML: host.fill(step, { title: game?.title ?? "" }) }))));
  if (songs.told) tell(songs.told.place, songs.told.key, songs.told.values, songs.told.kind, songs.told.more);
}

function chooser(id, act) {
  const input = host.element("input", { id, type: "file", multiple: true, className: "picker" });
  input.addEventListener("click", () => {
    input.value = "";
  });
  input.addEventListener("change", () => {
    if (input.files.length) act([...input.files]);
  });
  return [host.element("label", { className: "button", htmlFor: id }), input];
}

function build(root) {
  const { element } = host;
  [parts.earlierLabel, parts.earlierInput] = chooser("songs-earlier", openEarlier);
  [parts.pickLabel, parts.pickInput] = chooser("songs-pick", addFiles);
  parts.needGame = element("p", { className: "note" });
  parts.earlierHelp = element("p", {});
  parts.earlierStatus = element("p", { id: "songs-earlier-status", className: "status" });
  parts.earlier = element("div", {}, parts.earlierHelp, parts.earlierLabel, parts.earlierInput);
  parts.list = element("div", { id: "songs-list" });
  parts.waiting = element("div", { id: "songs-waiting" });
  parts.loopHelp = element("p", { className: "help" });
  parts.make = element("button", { id: "songs-make", type: "button", className: "button" });
  parts.waitBuild = element("p", { className: "note" });
  parts.cancel = element("button", { id: "songs-cancel", type: "button", className: "quiet" });
  parts.progress = element("progress", {});
  parts.status = element("p", { id: "songs-status", className: "status" });
  parts.download = element("a", { id: "songs-download", className: "button primary" });
  parts.steps = element("ol", { id: "songs-steps" });
  for (const status of [parts.status, parts.earlierStatus]) status.setAttribute("role", "status");
  parts.body = element("div", {}, parts.earlier, parts.earlierStatus, parts.list, parts.pickLabel, parts.pickInput,
                       parts.waiting, parts.loopHelp, parts.make, parts.waitBuild, parts.progress, parts.status,
                       parts.cancel, parts.download, parts.steps);
  parts.make.addEventListener("click", makeAll);
  parts.cancel.addEventListener("click", () => songs.making?.cancel());
  parts.download.addEventListener("click", () => {
    songs.kept = true;
  });
  // songs nobody downloaded go with the page
  window.addEventListener("beforeunload", (event) => {
    if (!songs.kept || songs.making || songs.waiting.some((row) => row.made)) event.preventDefault();
  });
  root.replaceChildren(parts.needGame, parts.body);
}

// ---- for page.js ----------------------------------------------------------------------------------------------------

export async function start(root, page) {
  const answer = await fetch("songs.json", { cache: "no-cache" });
  if (!answer.ok) throw new Error(`songs.json: ${answer.status}`);
  settings = await answer.json();
  host = page;
  build(root);
  draw();
}

// Another game or another language of the page: the names and the zip are that game's.
export function gameChanged() {
  refreshed();
  draw();
}

export function busy() {
  return Boolean(songs.making);
}

export function diagnostics() {
  const lines = [`Songs: ${songs.list.length}, files waiting: ${songs.waiting.length}`];
  if (songs.last) {
    lines.push(`Last song: ${(songs.last.size / 1e6).toFixed(1)} MB in ${songs.last.seconds.toFixed(1)} s`);
  }
  return lines;
}
