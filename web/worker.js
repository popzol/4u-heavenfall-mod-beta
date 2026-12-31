// The page's worker: the engine runs here so the page keeps responding. Messages are handled one at a time, in order.
//   in:   start {build}; check {file, language}; checkXx {file, language};
//         build {file, xx, personal, language, gameLanguage}; letters {file, picture};
//         songs {id, call, ...}: SONGS, below
//   out:  started {seconds}; checked {result}; checkedXx {result}; stage {stage}; advanced (the work moves on, at
//         most once a second: the page gives up work that stops, watch.js);
//         built {result, blob, seconds, memory, read: {pieces, bytes} of the game files}; lettered {result, blob};
//         songs {id, result} or {id, error}; failed {message}
import { Engine, GAME_FOLDER, LETTERS_FOLDER, SONGS_FOLDER, XX_FOLDER } from "./engine.js";

const ADVANCED_EVERY = 1000;      // ms

let engine;
let told = -ADVANCED_EVERY;

function advanced() {
  const now = performance.now();
  if (now - told < ADVANCED_EVERY) return;
  told = now;
  self.postMessage({ type: "advanced" });
}

// The engine's downloads tell each piece that arrives, so a slow connection is not taken for a stopped one.
const plainFetch = self.fetch;
self.fetch = async (...args) => {
  const answer = await plainFetch(...args);
  tellPieces(answer.clone());
  return answer;
};

async function tellPieces(answer) {
  try {
    const pieces = answer.body.getReader();
    while (!(await pieces.read()).done) advanced();
  } catch {
    // whoever asked for the file is told of the failure
  }
}

async function start({ build }) {
  const began = performance.now();
  const folder = new URL(`${build.pyodide}/`, self.location);
  const { loadPyodide } = await import(new URL("pyodide.mjs", folder).href);
  const bundle = await (await fetch(new URL(build.bundle, self.location))).arrayBuffer();
  engine = await Engine.start(loadPyodide, folder.href, bundle);
  engine.advanced = advanced;
  self.postMessage({ type: "started", seconds: (performance.now() - began) / 1000 });
}

function mounted(file, folder = GAME_FOLDER) {
  return engine.mountGame("WORKERFS", { files: [file] }, file.name, folder);
}

function check({ file, language }) {
  self.postMessage({ type: "checked", language, result: engine.check(mounted(file), language) });
}

function checkXx({ file, language }) {
  self.postMessage({ type: "checkedXx", result: engine.checkXx(mounted(file, XX_FOLDER), language) });
}

// `xx`: MH XX's File, or null; `gameLanguage`: Monster Hunter 4G's text language, or null
function build({ file, xx, personal, language, gameLanguage = null }) {
  const began = performance.now();
  const stage = (name) => self.postMessage({ type: "stage", stage: name });
  const { result, bytes } = engine.build(mounted(file), personal, language, stage, xx && mounted(xx, XX_FOLDER),
                                         gameLanguage);
  const blob = bytes && new Blob([bytes], { type: "application/zip" });
  self.postMessage({ type: "built", result, blob, seconds: (performance.now() - began) / 1000,
                     memory: engine.memory(), read: { ...engine.read } });
}

// `picture`: the pack's picture of the update's letters, a File
function letters({ file, picture }) {
  const { result, bytes } = engine.letters(mounted(file), mounted(picture, LETTERS_FOLDER));
  const blob = bytes && new Blob([bytes], { type: "image/png" });
  self.postMessage({ type: "lettered", result, blob });
}

// The player's songs. `state`: the library's list; the songs' bytes come and go as Blobs, which the browser may keep out
// of memory. `crcs` and `blobs` are Maps by the song's number.
const SONGS = {
  names: ({ state, font, waiting }) => engine.songNames(state, font, waiting),
  add: async ({ state, song, title, source }) => (
    engine.songAdd(state, new Uint8Array(await song.arrayBuffer()), title, source)),
  rename: ({ state, slot, title }) => engine.songRename(state, slot, title),
  remove: ({ state, slot }) => engine.songRemove(state, slot),
  open: ({ files }) => {
    const folder = engine.mountGame("WORKERFS", { files }, "", SONGS_FOLDER);
    const blobs = new Map();
    const result = engine.songsOpen(files.map((file) => folder + file.name),
                                    (number, bytes) => blobs.set(number, new Blob([bytes])));
    return { ...result, blobs };
  },
  pack: ({ state, font, title, crcs, blobs }) => {
    const { name, parts } = engine.songsPack(state, font, title, crcs);
    return { name, blob: new Blob(parts.map((part) => (typeof part === "number" ? blobs.get(part) : part)),
                                  { type: "application/zip" }) };
  },
};

// Its own failures go back with their id: they are not the mod's.
async function songs({ id, call, ...rest }) {
  try {
    self.postMessage({ type: "songs", id, result: await SONGS[call](rest) });
  } catch (error) {
    self.postMessage({ type: "songs", id, error: String(error?.message ?? error) });
  }
}

const HANDLERS = { start, check, checkXx, build, letters, songs };
let queue = Promise.resolve();

self.onmessage = ({ data }) => {
  queue = queue.then(() => HANDLERS[data.type](data)).catch((error) => {
    self.postMessage({ type: "failed", message: String(error?.message ?? error) });
  });
};
