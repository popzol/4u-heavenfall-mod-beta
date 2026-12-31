// The page: its texts, the options (options.json, drawn here), and the worker that checks the game and builds the mod.
// document.body.dataset.state says where it is: loading, idle, checking, ready, refused, building, built or failed;
// document.body.dataset.xx, MH XX's optional file: "" (none), checking, good or bad.
import { Watch } from "./watch.js";

const TEXTS = {
  es: {
    otherLanguage: "English",
    tagline: "Crea el mod de pantalla única en tu navegador, sin instalar nada.",
    privacy: "Todo se hace en este dispositivo: tu juego no se sube a ningún sitio.",
    gameTitle: "1. Elige tu juego",
    gameHelp: "Tu copia descifrada de Monster Hunter 4 Ultimate, europea o americana, o de Monster Hunter 4G 1.2 "
      + "(Rev 1), la japonesa (.3ds, .cia, .zcci o .zcia). El archivo no se modifica.",
    gameLanguage: "Idioma del juego",
    gameLanguageEng: "Inglés (traducción de Klark231)",
    gameLanguageJpn: "Japonés (日本語)",
    klarkPatch: "Si tienes instalado en el emulador el parche en inglés de Klark231, desinstálalo: el mod ya trae su traducción.",
    choose: "Elegir archivo",
    gameMissing: "¿No ves tu juego?",
    androidMissing: "Abre el menú lateral del selector y entra en el almacenamiento del móvil o en la tarjeta SD.",
    deckMissing: "Si el navegador no ve la tarjeta SD, copia el juego a Descargas o dale permiso con Flatseal, que se "
      + "instala desde Discover.",
    pcMissing: "Búscalo donde lo guardaste: el navegador puede abrir cualquier carpeta de tu PC.",
    xxTitle: "2. Monster Hunter XX (japonés)",
    xxHelp: "Opcional. Añade aspectos al equipo superpuesto y su diccionario japonés a MH4U. El mod tarda más en crearse.",
    xxChecking: "Comprobando Monster Hunter XX…",
    xxGood: "✓ Monster Hunter XX: {name}",
    xxBad: "✗ {problem}. El mod se creará sin Monster Hunter XX.",
    xxRemove: "Quitar Monster Hunter XX",
    xxChosen: "Has elegido Monster Hunter XX: vuelve a crear el mod.",
    xxRemoved: "Has quitado Monster Hunter XX: vuelve a crear el mod.",
    engine: "Preparando el motor (la primera vez descarga unos 15 MB)…",
    checking: "Comprobando el juego…",
    gameGood: "✓ Monster Hunter 4 Ultimate, {region}: {name}",
    gameGoodG: "✓ Monster Hunter 4G 1.2 (Rev 1): {name}. Está en japonés; en inglés lleva la traducción de Klark231.",
    gameBad: "✗ {problem}",
    optionsTitle: "3. Opciones",
    optionsHelp: "En Otros / calidad de vida puedes incluir las estrellas de misión. Cada cazador puede "
      + "activarlas o desactivarlas en START → Ajustes del mod → Interfaz → Menús.",
    optionsShow: "Ver y cambiar opciones",
    reset: "Restablecer",
    buildTitle: "4. Crea el mod",
    build: "Crear el mod",
    needGame: "Elige primero tu juego.",
    stageRom: "Leyendo tu juego…",
    stageWrite: "Creando el mod…",
    stageZip: "Empaquetándolo…",
    elapsed: "{text} {seconds} s.",
    elapsedXx: "{text} {seconds} s. Con Monster Hunter XX puede tardar unos minutos.",
    elapsedPhone: "{text} {seconds} s. En un móvil puede tardar varios minutos, más si has añadido Monster Hunter XX: deja "
      + "esta página delante y la pantalla encendida.",
    built: "✓ Mod creado: {files} archivos, {size} MB, en {seconds} s.",
    leftOut: "Se ha dejado fuera: {notices}",
    download: "Descargar {name}",
    changed: "Has cambiado las opciones: vuelve a crear el mod.",
    gameLanguageChanged: "Has cambiado el idioma del juego: vuelve a crear el mod.",
    failed: "✗ No se pudo crear el mod: {message}",
    stopped: "✗ La creación se ha parado: lleva {minutes} min sin avanzar nada. No es que tu dispositivo vaya lento. "
      + "Vuelve a intentarlo.",
    stoppedXx: "✗ La creación se ha parado: lleva {minutes} min sin avanzar nada. No es que tu dispositivo vaya lento. "
      + "Vuelve a intentarlo; si se repite, vuelve a copiar tu Monster Hunter XX, que puede estar dañado, o quítalo "
      + "para crear el mod sin él.",
    noAnswer: "El archivo lleva {minutes} min sin responder. Cópialo al almacenamiento de este dispositivo y vuelve a "
      + "elegirlo",
    unchecked: "No se pudo comprobar este archivo",
    noMemory: "✗ Este dispositivo se ha quedado sin memoria. Cierra otras aplicaciones y vuelve a intentarlo.",
    noEngine: "✗ No se pudo iniciar el motor. Comprueba tu conexión; si sigue igual, actualiza el navegador o usa una "
      + "versión reciente de Chrome o Firefox.",
    unsupported: "Este navegador no puede ejecutar esta página. Actualízalo o usa una versión reciente de Chrome o "
      + "Firefox.",
    noFiles: "No se han podido cargar los archivos de la página. Comprueba tu conexión y recárgala.",
    installTitle: "5. Instálalo",
    deleteOld: "Si ya tenías el mod, saca antes de <code>load/mods</code> la carpeta <code>{title}</code> y guárdala en "
      + "otro sitio: al poner la nueva encima quedarían archivos viejos que el juego seguiría cargando. Si era una "
      + "partida aleatoria, su semilla y sus ajustes están dentro. Si le añadiste canciones tuyas (paso 7), después de "
      + "poner la nueva vuelve a descomprimir encima el zip de tus canciones, o copia a la nueva la carpeta "
      + "<code>romfs/sound/bgm/custom</code> de la vieja.",
    move: "Mueve allí la carpeta <code>{title}</code>. Tiene que quedar <code>load/mods/{title}/romfs</code>; con una "
      + "carpeta de más por medio, el mod no carga y no avisa.",
    androidSteps: [
      "Descarga el zip y descomprímelo con tu gestor de archivos. Dentro está la carpeta <code>{title}</code>.",
      "Con el gestor de archivos, entra en la carpeta de usuario de Azahar (la que elegiste al abrirlo por primera "
        + "vez) y luego en <code>load/mods</code>. Si <code>mods</code> no existe, créala.",
      "{deleteOld}",
      "{move}",
      "Abre el juego y, en el menú de Azahar durante la partida, elige el diseño de pantalla «Single Screen» "
        + "(pantalla única).",
    ],
    deckSteps: [
      "En el Modo Escritorio, descarga el zip y descomprímelo (clic derecho, Extraer). Dentro está la carpeta "
        + "<code>{title}</code>.",
      "En Azahar, abre <code>File &gt; Open Azahar Folder &gt; User Folder</code> y entra en <code>load/mods</code>. "
        + "Si <code>mods</code> no existe, créala.",
      "{deleteOld}",
      "{move}",
      "En Azahar, elige <code>View &gt; Screen Layout &gt; Single Screen</code> y abre el juego.",
    ],
    pcSteps: [
      "Descarga el zip y descomprímelo. Dentro está la carpeta <code>{title}</code>.",
      "En Azahar, abre <code>File &gt; Open Azahar Folder &gt; User Folder</code> (en Citra, su carpeta de usuario) y "
        + "entra en <code>load/mods</code>. Si <code>mods</code> no existe, créala.",
      "{deleteOld}",
      "{move}",
      "En el emulador, elige <code>View &gt; Screen Layout &gt; Single Screen</code> y abre el juego.",
    ],
    otherRegion: "Esta es la carpeta del juego europeo; la del americano es <code>{usa}</code> y la de Monster Hunter 4G, "
      + "<code>{jpn}</code>. Al elegir tu juego se muestra la tuya.",
    deckUntested: "Estos pasos aún no se han probado en una Steam Deck real. Si algo no coincide, avisa y adjunta los "
      + "datos técnicos.",
    lettersTitle: "6. Pack de texturas HD (opcional)",
    lettersHelp: "Con un pack de texturas HD hecho para la actualización del juego, las letras del mod se quedan en "
      + "resolución normal. Elige la imagen de las letras de tu pack, <code>{source}</code>, y esta página crea con "
      + "ella la del mod. Si tu pack ya tiene <code>{target}</code>, no necesita nada.",
    chooseLetters: "Elegir la imagen de las letras",
    lettersNeedGame: "Elige primero tu juego (paso 1).",
    lettersMaking: "Creando las letras del mod…",
    lettersGood: "✓ Letras del mod listas: {name}",
    lettersBadName: "✗ Esa no es la imagen de las letras: su nombre empieza por {source}.",
    lettersBadGame: "✗ Este juego no tiene actualización: su pack no necesita esto.",
    lettersBadPicture: "✗ No se pudo leer esa imagen.",
    lettersPlace: "Ponla en la carpeta de tu pack, <code>load/textures/{title}</code>, dentro de la carpeta de usuario "
      + "del emulador, y vuelve a abrir el juego.",
    songsTitle: "7. Tus canciones (opcional)",
    songsHelp: "Añade tu propia música a la caja de música y a los combates: se guarda en un zip aparte y no hace falta "
      + "volver a crear el mod. El mod tiene que llevar la caja de música (en las opciones).",
    songsShow: "Añadir o cambiar mis canciones",
    songsFailed: "✗ No se ha podido cargar esta parte de la página. Comprueba tu conexión y ábrela otra vez.",
    diagnostics: "Datos técnicos",
    diagnosticsHelp: "Si algo falla, copia esto en tu aviso de error.",
    windows: "En Windows es más cómodo el programa: instala el mod en el emulador por ti y lo quita con un botón.",
    programLink: "Descargar el programa",
    source: "Código fuente",
    license: "Licencia",
    thirdParty: "Otros componentes",
    trademark: "Esta página no incluye ni distribuye archivos del juego. Monster Hunter es una marca de Capcom; este "
      + "proyecto no está afiliado a Capcom ni a Nintendo.",
  },
  en: {
    otherLanguage: "Español",
    tagline: "Make the single-screen mod in your browser, with nothing to install.",
    privacy: "Everything happens on this device: your game is never uploaded.",
    gameTitle: "1. Choose your game",
    gameHelp: "Your decrypted copy of Monster Hunter 4 Ultimate, European or American, or of Monster Hunter 4G 1.2 "
      + "(Rev 1), the Japanese one (.3ds, .cia, .zcci or .zcia). The file is never modified.",
    gameLanguage: "Game language",
    gameLanguageEng: "English (Klark231's translation)",
    gameLanguageJpn: "Japanese (日本語)",
    klarkPatch: "If Klark231's English Patch is installed in your emulator, uninstall it: the mod brings his translation by itself.",
    choose: "Choose file",
    gameMissing: "Can't see your game?",
    androidMissing: "Open the picker's side menu and go to your phone's storage or SD card.",
    deckMissing: "If the browser can't see the SD card, copy the game to Downloads or give it permission with Flatseal, "
      + "which you can install from Discover.",
    pcMissing: "Look for it where you saved it: the browser can open any folder on your PC.",
    xxTitle: "2. Monster Hunter XX (Japanese)",
    xxHelp: "Optional. Adds Layered Gear looks and its Japanese dictionary to MH4U. The mod takes longer to make.",
    xxChecking: "Checking Monster Hunter XX…",
    xxGood: "✓ Monster Hunter XX: {name}",
    xxBad: "✗ {problem}. The mod will be made without Monster Hunter XX.",
    xxRemove: "Remove Monster Hunter XX",
    xxChosen: "You chose Monster Hunter XX: make the mod again.",
    xxRemoved: "You removed Monster Hunter XX: make the mod again.",
    engine: "Getting the engine ready (the first time downloads about 15 MB)…",
    checking: "Checking the game…",
    gameGood: "✓ Monster Hunter 4 Ultimate, {region}: {name}",
    gameGoodG: "✓ Monster Hunter 4G 1.2 (Rev 1): {name}. It is in Japanese; in English it carries Klark231's "
      + "translation.",
    gameBad: "✗ {problem}",
    optionsTitle: "3. Options",
    optionsHelp: "Under Other / QoL you can include quest stars. Each hunter can turn them on or off under "
      + "START → Mod Settings → Interface → Menus.",
    optionsShow: "See and change options",
    reset: "Reset",
    buildTitle: "4. Make the mod",
    build: "Make the mod",
    needGame: "Choose your game first.",
    stageRom: "Reading your game…",
    stageWrite: "Making the mod…",
    stageZip: "Packing it…",
    elapsed: "{text} {seconds} s.",
    elapsedXx: "{text} {seconds} s. With Monster Hunter XX it may take a few minutes.",
    elapsedPhone: "{text} {seconds} s. On a phone it may take several minutes, more if you added Monster Hunter XX: keep "
      + "this page in front and the screen on.",
    built: "✓ Mod ready: {files} files, {size} MB, in {seconds} s.",
    leftOut: "Left out: {notices}",
    download: "Download {name}",
    changed: "You changed the options: make the mod again.",
    gameLanguageChanged: "You changed the game's language: make the mod again.",
    failed: "✗ The mod could not be made: {message}",
    stopped: "✗ Making the mod has stopped: nothing has moved for {minutes} min. This is not your device being slow. "
      + "Try again.",
    stoppedXx: "✗ Making the mod has stopped: nothing has moved for {minutes} min. This is not your device being slow. "
      + "Try again; if it happens again, copy your Monster Hunter XX anew, as it may be damaged, or remove it to make "
      + "the mod without it.",
    noAnswer: "The file has not answered for {minutes} min. Copy it to this device's storage and choose it again",
    unchecked: "This file could not be checked",
    noMemory: "✗ This device ran out of memory. Close other apps and try again.",
    noEngine: "✗ The engine could not start. Check your connection; if it keeps failing, update your browser or use a "
      + "recent version of Chrome or Firefox.",
    unsupported: "This browser cannot run this page. Update it or use a recent version of Chrome or Firefox.",
    noFiles: "The page's files could not be loaded. Check your connection and reload it.",
    installTitle: "5. Install it",
    deleteOld: "If you already had the mod, first move the <code>{title}</code> folder out of <code>load/mods</code> and "
      + "keep it somewhere else: copying over it would leave old files that the game would still load. If it was a "
      + "randomized game, its seed and settings are inside. If you added songs of your own (step 7), once the new one is "
      + "in place extract your songs' zip on top again, or copy the old one's <code>romfs/sound/bgm/custom</code> folder "
      + "into the new one.",
    move: "Move the <code>{title}</code> folder there. It must end up as <code>load/mods/{title}/romfs</code>; with an "
      + "extra folder in between, the mod doesn't load and nothing tells you.",
    androidSteps: [
      "Download the zip and extract it with your file manager. Inside is the <code>{title}</code> folder.",
      "In the file manager, open Azahar's user folder (the one you chose when you first opened it), then "
        + "<code>load/mods</code>. If <code>mods</code> doesn't exist, create it.",
      "{deleteOld}",
      "{move}",
      "Open the game and, in Azahar's in-game menu, choose the \"Single Screen\" screen layout.",
    ],
    deckSteps: [
      "In Desktop Mode, download the zip and extract it (right click, Extract). Inside is the <code>{title}</code> "
        + "folder.",
      "In Azahar, open <code>File &gt; Open Azahar Folder &gt; User Folder</code> and go to <code>load/mods</code>. If "
        + "<code>mods</code> doesn't exist, create it.",
      "{deleteOld}",
      "{move}",
      "In Azahar, choose <code>View &gt; Screen Layout &gt; Single Screen</code> and open the game.",
    ],
    pcSteps: [
      "Download the zip and extract it. Inside is the <code>{title}</code> folder.",
      "In Azahar, open <code>File &gt; Open Azahar Folder &gt; User Folder</code> (in Citra, its user folder) and go to "
        + "<code>load/mods</code>. If <code>mods</code> doesn't exist, create it.",
      "{deleteOld}",
      "{move}",
      "In the emulator, choose <code>View &gt; Screen Layout &gt; Single Screen</code> and open the game.",
    ],
    otherRegion: "This is the European game's folder; the American game's is <code>{usa}</code> and Monster Hunter 4G's, "
      + "<code>{jpn}</code>. Yours appears once you choose your game.",
    deckUntested: "These steps haven't been tried on a real Steam Deck yet. If something doesn't match, please report "
      + "it with the technical details.",
    lettersTitle: "6. HD texture pack (optional)",
    lettersHelp: "With an HD texture pack made for the game's update, the mod's letters stay at normal resolution. "
      + "Choose your pack's picture of the letters, <code>{source}</code>, and this page makes the mod's from it. If "
      + "your pack already has <code>{target}</code>, it needs nothing.",
    chooseLetters: "Choose the letters picture",
    lettersNeedGame: "Choose your game first (step 1).",
    lettersMaking: "Making the mod's letters…",
    lettersGood: "✓ The mod's letters are ready: {name}",
    lettersBadName: "✗ That is not the letters picture: its name starts with {source}.",
    lettersBadGame: "✗ This game has no update: its pack needs nothing here.",
    lettersBadPicture: "✗ That picture could not be read.",
    lettersPlace: "Put it in your pack's folder, <code>load/textures/{title}</code>, in the emulator's user folder, "
      + "and open the game again.",
    songsTitle: "7. Your songs (optional)",
    songsHelp: "Add your own music to the Jukebox and to the fights: it goes in a zip of its own, and the mod need not be "
      + "made again. The mod must have the Jukebox (in the options).",
    songsShow: "Add or change my songs",
    songsFailed: "✗ This part of the page could not be loaded. Check your connection and open it again.",
    diagnostics: "Technical details",
    diagnosticsHelp: "If something goes wrong, copy this into your bug report.",
    windows: "On Windows the program is easier: it installs the mod into the emulator for you and removes it with one "
      + "button.",
    programLink: "Download the program",
    source: "Source code",
    license: "License",
    thirdParty: "Other components",
    trademark: "This page does not include or distribute any game files. Monster Hunter is a trademark of Capcom; this "
      + "project is not affiliated with Capcom or Nintendo.",
  },
};
const EUR_TITLE = "0004000000126100";
const USA_TITLE = "0004000000126300";
const JPN_TITLE = "000400000011D700";        // Monster Hunter 4G
const STAGE_TEXTS = { rom: "stageRom", write: "stageWrite", zip: "stageZip" };
// The font page's pictures (core/game/data/generated/font_update_cells.json, old naming): a pack made on the update
// has the first; the mod's letters are the second
const LETTERS_SOURCE = "tex1_1024x1024_7322E3DF41DCAD98_11.png";
const LETTERS_TARGET = "tex1_1024x1024_4C512887312E1BC2_11.png";
const LETTERS_REASONS = { name: "lettersBadName", game: "lettersBadGame", picture: "lettersBadPicture" };
const SAVED_OPTIONS = "heavenfall-beta-options";
const SAVED_LANGUAGE = "heavenfall-beta-language";
const SAVED_GAME_LANGUAGE = "heavenfall-beta-game-language";      // Monster Hunter 4G's: "eng" or "jpn"

const page = {
  language: "en",
  gameLanguage: "eng",    // Monster Hunter 4G's text language (Settings.mh4g_language)
  platform: "android",
  build: null,            // build.json
  options: null,          // options.json
  values: {},             // the player's options by field
  file: null,             // the chosen game
  game: null,             // what core/app/web.py said of it (its text is in the language asked)
  xxFile: null,           // MH XX's file, optional
  xx: null,               // what core/app/web.py (check_xx) said of it
  worker: null,
  asked: [],              // what the worker still owes an answer to, in its order (its messages' types)
  watch: null,            // tells whether the worker still advances (watch.js)
  watchTimer: null,
  engineSeconds: null,
  building: null,         // while building: {began, text, timer, lock}
  result: null,           // the last mod made
  read: null,             // what its build read of the game files: {pieces, bytes}
  hidden: 0,              // times the page was hidden during the last build (a phone's browser may pause it)
  downloadUrl: null,
  failure: null,
  songs: null,            // songs.js, once the player opens the songs' part
  letters: null,          // an HD pack's picture of the update's letters: {file, result, url}
};

const $ = (selector) => document.querySelector(selector);

function text(key, values = {}) {
  return fill(TEXTS[page.language][key], values);
}

function fill(template, values) {
  return template.replace(/\{(\w+)\}/g, (whole, name) => (name in values ? values[name] : whole));
}

function setState(state) {
  document.body.dataset.state = state;
  refreshBuild();
  $("#game").disabled = state === "building";
  $("#xx").disabled = state === "building";
  $("#letters").disabled = state === "building";
  $("#progress").hidden = state !== "building";
  page.songs?.draw();
}

// The button waits for the game's check, for MH XX's, when one was chosen, and for a song being made (both need memory)
function refreshBuild() {
  const state = document.body.dataset.state;
  $("#build").disabled = !page.game?.ok || state === "building" || state === "checking"
    || document.body.dataset.xx === "checking" || Boolean(page.songs?.busy());
}

function setStatus(selector, message, kind = "") {
  const status = $(selector);
  status.textContent = message;
  status.className = `status ${kind}`;
}

function savedJson(key) {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? {};
  } catch {
    return {};
  }
}

function save(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // a browser with storage turned off: the options just aren't remembered
  }
}

// ---- language and platform ------------------------------------------------------------------------------------------

function firstLanguage() {
  const saved = savedJson(SAVED_LANGUAGE);
  if (saved === "es" || saved === "en") return saved;
  // the rule of the program (core/gui/i18n.py, language_for_locales)
  const tag = (navigator.languages?.[0] ?? navigator.language ?? "").toLowerCase();
  return tag.split("-")[0] === "es" ? "es" : "en";
}

// Monster Hunter 4G's language: the player's last choice, else the program's rule (core/gui/qt/state.py,
// default_mh4g_language): Japanese on a device in Japanese, English otherwise
function firstGameLanguage() {
  const saved = savedJson(SAVED_GAME_LANGUAGE);
  if (saved === "eng" || saved === "jpn") return saved;
  const tag = (navigator.languages?.[0] ?? navigator.language ?? "").toLowerCase();
  return tag.split("-")[0] === "ja" ? "jpn" : "eng";
}

// The device's install steps: a Steam Deck says only that it is Linux, so any Linux that is no Android opens on them.
function firstPlatform() {
  if (/android/i.test(navigator.userAgent)) return "android";
  return /linux|x11/i.test(navigator.userAgent) ? "deck" : "pc";
}

function drawTexts() {
  document.documentElement.lang = page.language;
  for (const element of document.querySelectorAll("[data-text]")) {
    element.textContent = text(element.dataset.text);
  }
  $("#language").textContent = text("otherLanguage");
  drawInstall();
  if (page.options) drawOptions();
  if (!page.file) setStatus("#build-status", text("needGame"));
}

function drawInstall() {
  const title = page.game?.title ?? EUR_TITLE;
  const parts = { title, deleteOld: text("deleteOld", { title }), move: text("move", { title }) };
  const steps = TEXTS[page.language][`${page.platform}Steps`];
  $("#install-steps").replaceChildren(...steps.map((step) => {
    const item = document.createElement("li");
    item.innerHTML = fill(fill(step, parts), parts);
    return item;
  }));
  const note = $("#install-note");
  note.hidden = Boolean(page.game?.title);
  note.innerHTML = text("otherRegion", { usa: USA_TITLE, jpn: JPN_TITLE });
  $("#install-untested").hidden = page.platform !== "deck";
  $("#install-program").hidden = page.platform !== "pc";
  $("#game-missing").textContent = text(`${page.platform}Missing`);
  $("#letters-help").innerHTML = text("lettersHelp", { source: LETTERS_SOURCE, target: LETTERS_TARGET });
  $("#letters-place").innerHTML = text("lettersPlace", { title });
  for (const tab of document.querySelectorAll(".tab")) {
    tab.setAttribute("aria-pressed", String(tab.dataset.platform === page.platform));
  }
}

// ---- options --------------------------------------------------------------------------------------------------------

function element(tag, properties = {}, ...children) {
  const made = Object.assign(document.createElement(tag), properties);
  made.append(...children.filter((child) => child !== null && child !== undefined));
  return made;
}

function helpOf(help) {
  return help ? element("p", { className: "help", textContent: help }) : null;
}

function allOptions() {
  return page.options[page.language].flatMap((section) => section.groups.flatMap((group) => group.options));
}

function isValid(option, value) {
  if (option.kind === "bool") return typeof value === "boolean";
  if (option.kind === "number") return Number.isInteger(value) && value >= option.minimum && value <= option.maximum;
  return option.choices.some((choice) => choice.value === value);
}

function startingValues() {
  const saved = savedJson(SAVED_OPTIONS);
  return Object.fromEntries(allOptions().map((option) => (
    [option.field, isValid(option, saved[option.field]) ? saved[option.field] : option.default])));
}

// A bool on, or a choice not on its first value (core/gui/options.py, Option.requires).
function isOn(field) {
  const option = allOptions().find((candidate) => candidate.field === field);
  if (!option) return true;
  return option.kind === "choice" ? page.values[field] !== option.choices[0].value : Boolean(page.values[field]);
}

function isEnabled(option) {
  return (!option.requires || isOn(option.requires)) || Boolean(option.also_with && isOn(option.also_with));
}

function optionsChanged() {
  save(SAVED_OPTIONS, page.values);
  refreshBuild();
  refreshOptions();
  if (page.building || page.result) askedAnew("changed");      // a failure's message stays
}

function optionChanged(field, value) {
  page.values[field] = value;
  optionsChanged();
}

function refreshOptions() {
  for (const option of allOptions()) {
    const box = document.querySelector(`[data-field="${option.field}"]`);
    const enabled = isEnabled(option);
    box.classList.toggle("off", !enabled);
    for (const control of box.querySelectorAll("input, select")) control.disabled = !enabled;
  }
  for (const hint of document.querySelectorAll("[data-hint]")) {
    const shown = JSON.parse(hint.dataset.hint);
    hint.textContent = shown.fields.every(isOn) ? shown.on : shown.off;
  }
}

function drawBool(option) {
  const input = element("input", { type: "checkbox", checked: page.values[option.field] });
  input.addEventListener("change", () => optionChanged(option.field, input.checked));
  return [element("label", { className: "line" }, input, element("span", { textContent: option.label })),
    helpOf(option.help)];
}

function drawSelect(option) {
  const select = element("select", { id: `option-${option.field}` }, ...option.choices.map((choice) => (
    element("option", { value: choice.value, textContent: choice.label }))));
  select.value = page.values[option.field];
  const chosenHelp = element("p", { className: "help" });
  const describe = () => {
    chosenHelp.textContent = option.choices.find((choice) => choice.value === select.value).help;
  };
  describe();
  select.addEventListener("change", () => {
    describe();
    optionChanged(option.field, select.value);
  });
  return [element("label", { className: "field", htmlFor: select.id, textContent: option.label }), helpOf(option.help),
    select, chosenHelp];
}

function drawRadios(option) {
  const radios = option.choices.map((choice) => {
    const input = element("input", { type: "radio", name: option.field, value: choice.value,
                                     checked: page.values[option.field] === choice.value });
    input.addEventListener("change", () => optionChanged(option.field, choice.value));
    return element("label", { className: "line" }, input, element("span", {},
      element("span", { textContent: choice.label }), helpOf(choice.help)));
  });
  return [element("fieldset", {}, element("legend", { textContent: option.label }), helpOf(option.help), ...radios)];
}

function drawNumber(option) {
  const input = element("input", { type: "range", id: `option-${option.field}`, min: option.minimum,
                                   max: option.maximum, step: option.step, value: page.values[option.field] });
  const shown = element("output", { textContent: page.values[option.field] });
  input.addEventListener("input", () => {
    shown.textContent = input.value;
  });
  input.addEventListener("change", () => optionChanged(option.field, Number(input.value)));
  return [element("label", { className: "field", htmlFor: input.id, textContent: option.label }), helpOf(option.help),
    element("div", { className: "number" }, input, shown)];
}

function drawOption(option) {
  const parts = option.kind === "bool" ? drawBool(option)
    : option.kind === "number" ? drawNumber(option)
      : option.compact ? drawSelect(option) : drawRadios(option);
  const box = element("div", { className: "option" }, ...parts);
  box.dataset.field = option.field;
  return box;
}

function drawGroup(group) {
  const hint = group.hint ? element("p", { className: "help" }) : null;
  if (hint) hint.dataset.hint = JSON.stringify(group.hint);
  // a group named as its first option would show the same words twice
  const title = group.title === group.options[0].label ? null
    : element("p", { className: "group-title", textContent: group.title });
  const warning = group.warning ? element("p", { className: "warning", textContent: group.warning }) : null;
  return element("div", { className: "group" }, title, warning, helpOf(group.description), hint,
    ...group.options.map(drawOption));
}

function drawOptions() {
  $("#options").replaceChildren(...page.options[page.language].flatMap((section) => [
    element("h3", { textContent: section.title }), ...section.groups.map(drawGroup)]));
  refreshOptions();
}

// ---- the worker -----------------------------------------------------------------------------------------------------

function stopWorker() {
  page.worker?.terminate();
  page.worker = null;
  page.asked = [];
  clearInterval(page.watchTimer);
  queueMicrotask(askAgain);
}

// What the songs' part asked of the worker (its SONGS) and has no answer yet, by id. Each question holds all it needs,
// so one that a stopped worker leaves unanswered goes to the next worker; so do the letters' picture and MH XX's file.
const asked = new Map();
let questions = 0;

function askSongs(call, values) {
  return new Promise((resolve, reject) => {
    questions += 1;
    const message = { ...values, type: "songs", id: questions, call };
    asked.set(questions, { message, resolve, reject });
    ask(message);
  });
}

function askAgain() {
  for (const { message } of asked.values()) ask(message);
  if (document.body.dataset.state === "checking" && !page.asked.includes("check")) checkGame();
  if (page.letters && !page.letters.result) askLetters();
  if (document.body.dataset.xx === "checking" && !page.asked.includes("checkXx")) checkXx();
}

// A new worker starts empty: nothing of an earlier build stays in memory.
function theWorker() {
  if (!page.worker) {
    page.worker = new Worker("worker.js", { type: "module" });
    page.worker.onmessage = ({ data }) => {
      page.watch.advanced();
      HANDLERS[data.type](data);
      if (data.type !== "advanced" && data.type !== "stage") page.asked.shift();
    };
    page.worker.onerror = (event) => engineFailed(event.message || "worker");
    page.engineSeconds = null;
    page.watch = new Watch();
    page.watchTimer = setInterval(watchWork, 1000);
    page.asked = ["start"];
    page.worker.postMessage({ type: "start", build: page.build });
  }
  return page.worker;
}

function ask(message) {
  theWorker().postMessage(message);
  page.asked.push(message.type);
}

function watchWork() {
  if (!page.asked.length) page.watch.rest();
  else if (page.watch.tick(performance.now())) workStopped();
}

// The worker has stopped for good (watch.js): it is ended, and the player told what stopped and what to do.
function workStopped() {
  const [work] = page.asked;
  const waitingForLetters = lettersAwaited();
  const { building } = page;
  const minutes = Math.round(page.watch.silence / 60000);
  const detail = `${work} stopped, ${minutes} min without progress${building ? ` (${building.text})` : ""}`;
  if (work === "start") {
    engineFailed(detail);
    return;
  }
  page.failure = detail;
  if (work === "songs") {               // the oldest question is the one that never came back: it is not asked again
    const [[id, question]] = asked;
    asked.delete(id);
    question.reject(new Error(text("noAnswer", { minutes })));
  }
  stopWorker();
  stopBuilding();
  if (building) {
    setStatus("#build-status", text(building.xx ? "stoppedXx" : "stopped", { minutes }), "bad");
    setState("failed");
  } else if (work === "check") {
    refuseGame(text("noAnswer", { minutes }));
  } else if (waitingForLetters) {
    refuseLetters();
  }
  uncheckedXx(work === "checkXx" ? text("noAnswer", { minutes }) : undefined);
  drawDiagnostics();
}

function refuseGame(problem) {
  page.game = { ok: false, problem };
  setStatus("#game-status", text("gameBad", { problem }), "bad");
  setStatus("#build-status", text("needGame"));
  setState("refused");
}

function lettersAwaited() {
  return page.letters && page.asked.lastIndexOf("letters") === 0;
}

function refuseLetters() {
  page.letters.result = { ok: false, reason: "picture" };
  showLetters();
}

// The check being answered is the chosen file's: not that of one taken out, or changed for another, meanwhile.
function xxAwaited() {
  return document.body.dataset.xx === "checking" && page.asked.lastIndexOf("checkXx") === 0;
}

// MH XX's check, if one was under way, ended with the worker or with an error: the page must not wait for it.
function uncheckedXx(problem = text("unchecked")) {
  if (document.body.dataset.xx !== "checking") return;
  page.xx = { ok: false, problem };
  document.body.dataset.xx = "bad";
  showXx();
  refreshBuild();
}

function engineFailed(detail) {
  page.failure = detail;
  for (const { reject } of asked.values()) reject(new Error(text("noEngine")));
  asked.clear();
  stopWorker();
  stopBuilding();
  if (page.letters && !page.letters.result) forgetLetters();
  uncheckedXx();
  setStatus(page.game ? "#build-status" : "#game-status", text("noEngine"), "bad");
  setState("failed");
  drawDiagnostics();
}

const HANDLERS = {
  advanced() {},
  started({ seconds }) {
    page.engineSeconds = seconds;
    page.watch = new Watch();          // a download's silences say nothing of the device's
    if (document.body.dataset.state === "checking") setStatus("#game-status", text("checking"));
    if (document.body.dataset.xx === "checking") setStatus("#xx-status", text("xxChecking"));
    if (page.letters && !page.letters.result) showLetters();
    drawDiagnostics();
  },
  checkedXx({ result }) {
    if (!xxAwaited()) return;
    page.xx = result;
    document.body.dataset.xx = result.ok ? "good" : "bad";
    showXx();
    refreshBuild();
    drawDiagnostics();
  },
  checked({ result, language = page.language }) {
    if (language !== page.language) {
      checkGame();
      return;
    }
    page.game = result;
    $("#game-language-row").hidden = !(result.ok && result.mh4g);
    $("#klark-patch").hidden = !(result.ok && result.mh4g);    // the page cannot take it out itself
    if (result.ok) {
      setStatus("#game-status", text(result.mh4g ? "gameGoodG" : "gameGood", { region: result.region,
                                                                             name: page.file.name }), "good");
      setStatus("#build-status", "");
      setState("ready");
    } else {
      refuseGame(result.problem);
    }
    drawInstall();
    page.songs?.gameChanged();
  },
  songs({ id, result, error }) {
    const question = asked.get(id);
    asked.delete(id);
    if (error === undefined) question?.resolve(result);
    else question?.reject(new Error(error));
  },
  stage({ stage }) {
    if (page.building) {
      page.building.text = text(STAGE_TEXTS[stage]);
      showElapsed();
    }
  },
  built({ result, blob, seconds, memory, read }) {
    stopWorker();
    stopBuilding();
    uncheckedXx();          // asked again meanwhile (the page's language changed)
    page.read = read;
    if (!result.ok) {
      page.failure = result.problem;
      setStatus("#build-status", text("failed", { message: result.problem }), "bad");
      setState("failed");
      drawDiagnostics();
      return;
    }
    page.result = { ...result, size: blob.size, seconds, memory };
    page.downloadUrl = URL.createObjectURL(blob);
    const link = $("#download");
    link.href = page.downloadUrl;
    link.setAttribute("download", result.zip_name);
    link.hidden = false;
    showBuilt();
    setState("built");
    drawDiagnostics();
  },
  lettered({ result, blob }) {
    if (!lettersAwaited()) return;          // another game or picture chosen meanwhile
    page.letters.result = result;
    if (result.ok) page.letters.url = URL.createObjectURL(blob);
    showLetters();
    drawDiagnostics();
  },
  failed({ message }) {
    if (page.engineSeconds === null) {
      engineFailed(message);
      return;
    }
    page.failure = message;
    const [work] = page.asked;
    if (work === "letters" || work === "checkXx") {
      if (lettersAwaited()) refuseLetters();
      else if (xxAwaited()) uncheckedXx();
      drawDiagnostics();
      return;
    }
    stopWorker();
    stopBuilding();
    uncheckedXx();
    const key = /memory|MemoryError/i.test(message) ? "noMemory" : "failed";
    setStatus(page.game ? "#build-status" : "#game-status", text(key, { message }), "bad");
    setState("failed");
    drawDiagnostics();
  },
};

function showBuilt() {
  const { files, size, seconds, notices, zip_name: name } = page.result;
  $("#download").textContent = text("download", { name });
  const done = text("built", { files, size: (size / 1e6).toFixed(0), seconds: seconds.toFixed(0) });
  const leftOut = notices.length ? ` ${text("leftOut", { notices: notices.join("; ") })}` : "";
  setStatus("#build-status", done + leftOut, "good");
}

function forgetMod() {
  if (page.downloadUrl) URL.revokeObjectURL(page.downloadUrl);
  page.downloadUrl = null;
  page.result = null;
  $("#download").hidden = true;
}

function showXx() {
  if (!page.xx) return;
  if (page.xx.ok) setStatus("#xx-status", text("xxGood", { name: page.xxFile.name }), "good");
  else setStatus("#xx-status", text("xxBad", { problem: page.xx.problem }), "bad");
}

// What the player asks for has changed: the mod made, or being made, is not it any more (`why` says so), and what failed
// may not fail again.
function askedAnew(why) {
  const had = page.building || page.result;
  if (page.building) {
    stopWorker();
    stopBuilding();
  }
  forgetMod();
  if (["building", "built", "failed"].includes(document.body.dataset.state) && page.game?.ok) {
    setStatus("#build-status", had ? text(why) : "");
    setState("ready");
  }
  drawDiagnostics();
}

function checkXx() {
  page.xx = null;
  document.body.dataset.xx = "checking";
  $("#xx-remove").hidden = false;
  setStatus("#xx-status", page.worker ? text("xxChecking") : text("engine"));
  refreshBuild();
  ask({ type: "checkXx", file: page.xxFile, language: page.language });
  drawDiagnostics();
}

function removeXx() {
  if (page.xx?.ok) askedAnew("xxRemoved");      // a mod made without the file (it was refused) stays
  page.xxFile = null;
  page.xx = null;
  document.body.dataset.xx = "";
  $("#xx-remove").hidden = true;
  setStatus("#xx-status", "");
  refreshBuild();
  drawDiagnostics();
}

// ---- the letters for an HD pack -------------------------------------------------------------------------------------

function showLetters() {
  const letters = page.letters;
  const link = $("#letters-download");
  link.hidden = !letters?.url;
  $("#letters-place").hidden = !letters?.url;
  if (!letters) {
    setStatus("#letters-status", "");
    return;
  }
  const { result } = letters;
  if (!result) {
    setStatus("#letters-status", page.worker && page.engineSeconds !== null ? text("lettersMaking") : text("engine"));
  } else if (result.ok) {
    link.href = letters.url;
    link.setAttribute("download", result.name);
    link.textContent = text("download", { name: result.name });
    setStatus("#letters-status", text("lettersGood", { name: result.name }), "good");
  } else {
    setStatus("#letters-status", text(LETTERS_REASONS[result.reason], { source: LETTERS_SOURCE }), "bad");
  }
}

function forgetLetters() {
  if (page.letters?.url) URL.revokeObjectURL(page.letters.url);
  page.letters = null;
  showLetters();
}

function makeLetters(picture) {
  forgetLetters();
  if (!page.game?.ok) {
    setStatus("#letters-status", text("lettersNeedGame"), "bad");
    return;
  }
  page.letters = { file: picture, result: null, url: null };
  showLetters();
  askLetters();
}

function askLetters() {
  ask({ type: "letters", file: page.file, picture: page.letters.file });
}

function gameLanguageChanged() {
  page.gameLanguage = $("#game-language").value;
  save(SAVED_GAME_LANGUAGE, page.gameLanguage);
  askedAnew("gameLanguageChanged");
  drawDiagnostics();
}

function checkGame() {
  forgetMod();
  $("#game-language-row").hidden = !page.game?.mh4g;
  $("#klark-patch").hidden = !page.game?.mh4g;
  page.failure = null;
  setState("checking");
  setStatus("#game-status", page.worker ? text("checking") : text("engine"));
  setStatus("#build-status", "");
  ask({ type: "check", file: page.file, language: page.language });
  drawInstall();
  drawDiagnostics();
}

// The phone's warning on the phone's tab only; on a PC or a Steam Deck only MH XX makes the wait worth telling
function showElapsed() {
  const seconds = Math.round((performance.now() - page.building.began) / 1000);
  const key = page.platform === "android" ? "elapsedPhone" : page.building.xx ? "elapsedXx" : "elapsed";
  setStatus("#build-status", text(key, { text: page.building.text, seconds }));
}

function startBuilding() {
  forgetMod();
  page.failure = null;
  page.read = null;
  page.hidden = 0;
  page.building = { began: performance.now(), text: text("stageRom"), xx: Boolean(page.xx?.ok), timer: null,
                    lock: null };
  page.building.timer = setInterval(showElapsed, 1000);
  showElapsed();
  setState("building");
  ask({ type: "build", file: page.file, xx: page.building.xx ? page.xxFile : null, personal: page.values,
        language: page.language, gameLanguage: page.game?.mh4g ? page.gameLanguage : null });
  keepScreenOn();
}

// The screen stays on while the mod is made: a phone that sleeps may stop the page. The browser lets the lock go each
// time the page is hidden, so it is asked again when the player comes back (connect).
async function keepScreenOn() {
  try {
    const lock = await navigator.wakeLock?.request("screen");
    if (page.building && !page.building.lock) page.building.lock = lock;
    else lock?.release();
  } catch {
    // refused (low battery, or a page without https): the build still goes on
  }
}

function pageShown() {
  if (!page.building) return;
  if (document.visibilityState === "hidden") {
    page.hidden += 1;
    page.building.lock = null;          // the browser has let it go
  } else {
    keepScreenOn();
  }
}

function stopBuilding() {
  if (!page.building) return;
  clearInterval(page.building.timer);
  page.building.lock?.release();
  page.building = null;
}

// ---- the player's songs ---------------------------------------------------------------------------------------------

// Loaded the first time the player opens it; a failure (no connection) is tried again the next time.
async function openSongs() {
  if (!$("#songs-box").open || page.songs || page.songsLoading) return;
  page.songsLoading = true;
  setStatus("#songs-loading", "");
  try {
    const songs = await import("./songs.js");
    await songs.start($("#songs"), {
      language: () => page.language,
      game: () => (page.game?.ok ? page.game : null),
      building: () => Boolean(page.building),
      ask: askSongs,
      changed: () => {
        refreshBuild();
        drawDiagnostics();
      },
      fill,
      element,
    });
    page.songs = songs;
  } catch (error) {
    page.failure = String(error);
    setStatus("#songs-loading", text("songsFailed"), "bad");
    drawDiagnostics();
  }
  page.songsLoading = false;
}

// ---- diagnostics ----------------------------------------------------------------------------------------------------

function drawDiagnostics() {
  const megabytes = (bytes) => `${(bytes / 1e6).toFixed(0)} MB`;
  const lines = [
    `Heavenfall Beta ${page.build?.version ?? "?"}, Pyodide ${page.build?.pyodide_version ?? "?"}`,
    `Browser: ${navigator.userAgent}`,
    `Memory of this device: ${navigator.deviceMemory ? `${navigator.deviceMemory} GB or more` : "unknown"}`,
    `Screen stays on: ${"wakeLock" in navigator ? "yes" : "no"}. Folder writing: ${"showDirectoryPicker" in window ? "yes" : "no"}.`,
  ];
  if (page.file) {
    lines.push(`Game: ${megabytes(page.file.size)}${page.game?.mh4g ? `, Monster Hunter 4G in ${page.gameLanguage}` : ""}`);
  }
  if (page.xxFile) {
    lines.push(`MH XX: ${megabytes(page.xxFile.size)}, ${page.xx ? (page.xx.ok ? "used" : "refused") : "checking"}`);
  }
  if (page.engineSeconds !== null) lines.push(`Engine started in ${page.engineSeconds.toFixed(1)} s`);
  if (page.result) {
    lines.push(`Mod: ${page.result.title}, ${page.result.version}, ${page.result.files} files, `
      + `${megabytes(page.result.size)}, in ${page.result.seconds.toFixed(1)} s, memory ${megabytes(page.result.memory ?? 0)}`);
  }
  if (page.read) lines.push(`Read of the game files: ${page.read.pieces} pieces, ${megabytes(page.read.bytes)}`);
  if (page.hidden) lines.push(`Page hidden while making the mod: ${page.hidden} times`);
  if (page.letters) {
    const result = page.letters.result;
    lines.push(`Letters picture: ${megabytes(page.letters.file.size)}, `
      + `${result ? (result.ok ? result.name : `refused (${result.reason})`) : "making"}`);
  }
  if (page.songs) lines.push(...page.songs.diagnostics());
  if (page.failure) lines.push(`Failure: ${page.failure}`);
  $("#diagnostics-text").textContent = lines.join("\n");
}

// ---- start ----------------------------------------------------------------------------------------------------------

function connect() {
  $("#language").addEventListener("click", () => {
    page.language = page.language === "es" ? "en" : "es";
    save(SAVED_LANGUAGE, page.language);
    drawTexts();
    if (page.result) showBuilt();
    else if (page.file && ["ready", "refused"].includes(document.body.dataset.state)) checkGame();
    if (page.xx?.ok) showXx();
    else if (page.xx) checkXx();       // its refusal, told again in the new language
    showLetters();
    page.songs?.gameChanged();
  });
  $("#songs-box").addEventListener("toggle", openSongs);
  for (const tab of document.querySelectorAll(".tab")) {
    tab.addEventListener("click", () => {
      page.platform = tab.dataset.platform;
      drawInstall();
      if (page.building) showElapsed();
    });
  }
  // emptied each time, or choosing the same file again (after a failure) would change nothing and do nothing
  $("#game").addEventListener("click", (event) => {
    event.target.value = "";
  });
  $("#game").addEventListener("change", (event) => {
    const [file] = event.target.files;
    if (!file) return;
    page.file = file;
    page.game = null;
    forgetLetters();
    stopWorker();
    checkGame();
    if (page.xxFile && !page.xx?.ok) checkXx();      // its check went with the stopped worker
  });
  $("#xx").addEventListener("click", (event) => {
    event.target.value = "";
  });
  $("#xx").addEventListener("change", (event) => {
    const [file] = event.target.files;
    if (!file) return;
    page.xxFile = file;
    askedAnew("xxChosen");
    checkXx();
  });
  $("#xx-remove").addEventListener("click", removeXx);
  $("#letters").addEventListener("click", (event) => {
    event.target.value = "";
  });
  $("#letters").addEventListener("change", (event) => {
    const [file] = event.target.files;
    if (file) makeLetters(file);
  });
  $("#game-language").addEventListener("change", gameLanguageChanged);
  $("#reset").addEventListener("click", () => {
    save(SAVED_OPTIONS, {});
    page.values = startingValues();
    drawOptions();
    optionsChanged();
  });
  $("#build").addEventListener("click", startBuilding);
  document.addEventListener("visibilitychange", pageShown);
}

async function start() {
  page.language = firstLanguage();
  page.gameLanguage = firstGameLanguage();
  page.platform = firstPlatform();
  $("#game-language").value = page.gameLanguage;
  connect();
  drawTexts();
  drawDiagnostics();
  if (!window.Worker || !window.WebAssembly) {
    $("#unsupported").textContent = text("unsupported");
    $("#unsupported").hidden = false;
    return;
  }
  try {
    const load = async (name) => {
      const answer = await fetch(name, { cache: "no-cache" });
      if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
      return answer.json();
    };
    [page.build, page.options] = await Promise.all([load("build.json"), load("options.json")]);
  } catch (error) {
    page.failure = String(error);
    $("#unsupported").textContent = text("noFiles");
    $("#unsupported").hidden = false;
    drawDiagnostics();
    return;
  }
  page.values = startingValues();
  drawOptions();
  drawDiagnostics();
  setState("idle");
}

start();
