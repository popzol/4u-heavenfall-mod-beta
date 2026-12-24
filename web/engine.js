// The mod's engine: Python for the browser (Pyodide) with Heavenfall Beta's code, and the calls the page needs from
// core/app/web.py. It knows nothing of the page: worker.js runs it in a browser, and it runs the same way anywhere else.

export const GAME_FOLDER = "/game";
export const XX_FOLDER = "/xx";      // MH XX's file, optional
export const LETTERS_FOLDER = "/letters";      // an HD pack's picture of the update's letters, optional
export const SONGS_FOLDER = "/songs";      // an earlier zip of the player's songs, or its files
const ZIP_PATH = "/tmp/mod.zip";
const LETTERS_PATH = "/tmp/letters.png";

export class Engine {
  constructor(py, web) {
    this.py = py;
    this.web = web;
    this.read = { pieces: 0, bytes: 0 };    // what the last build read of the game files
    this.advanced = () => {};               // called each time the work moves on: a piece read, a file written
    this.telling(py.FS.filesystems.MEMFS.ops_table.file.stream);
  }

  // Python started from `indexURL`, with the zstandard package and `bundle` (the mod's code as a zip's bytes).
  static async start(loadPyodide, indexURL, bundle) {
    const py = await loadPyodide({ indexURL });
    await py.loadPackage("zstandard", { messageCallback: () => {} });
    py.unpackArchive(bundle, "zip", { extractDir: "/app" });
    py.runPython("import sys; sys.dont_write_bytecode = True; sys.path.insert(0, '/app')");
    return new Engine(py, py.pyimport("core.app.web"));
  }

  // A game's file seen by Python in `folder` (GAME_FOLDER, or XX_FOLDER for MH XX's), through the file system `kind`
  // (a browser's File needs WORKERFS, which reads only the pieces asked for). Returns its path.
  mountGame(kind, options, name, folder = GAME_FOLDER) {
    const { FS } = this.py;
    if (FS.analyzePath(folder).exists) {
      FS.unmount(folder);
    } else {
      FS.mkdirTree(folder);
    }
    this.counted(FS.filesystems[kind].stream_ops);
    FS.mount(FS.filesystems[kind], options, folder);
    return `${folder}/${name}`;
  }

  // Each read of a file of `ops`'s file system counted in this.read: a phone's browser pays for each read of the
  // player's file, so their number is in the page's technical details.
  counted(ops) {
    ops.counter = this.read;
    ops.owner = this;
    if (ops.uncounted) return;
    ops.uncounted = ops.read;
    ops.read = function read(...args) {
      const done = ops.uncounted.apply(this, args);
      ops.counter.pieces += 1;
      ops.counter.bytes += done;
      ops.owner.advanced();
      return done;
    };
  }

  // Each write of a file of Python's own (the mod's) told as progress.
  telling(ops) {
    const { write } = ops;
    const engine = this;
    ops.write = function told(...args) {
      engine.advanced();
      return write.apply(this, args);
    };
  }

  // A Python dict as a plain object.
  plain(result) {
    const value = result.toJs({ dict_converter: Object.fromEntries });
    result.destroy();
    return value;
  }

  check(game, language) {
    return this.plain(this.web.check_game(game, language));
  }

  checkXx(xx, language) {
    return this.plain(this.web.check_xx(xx, language));
  }

  // The mod: `result` (core/app/web.py, build) and `bytes`, the zip (null when it was refused). `xx`: MH XX's file's
  // path, or null; `gameLanguage`: Monster Hunter 4G's text language ("eng" or "jpn"), or null. this.read says what it
  // read of the game files.
  build(game, personal, language, stage, xx = null, gameLanguage = null) {
    Object.assign(this.read, { pieces: 0, bytes: 0 });
    const options = this.py.toPy(personal);
    const result = this.plain(this.web.build(game, ZIP_PATH, options, language, stage, xx, gameLanguage));
    options.destroy();
    if (!result.ok) {
      return { result, bytes: null };
    }
    const bytes = this.py.FS.readFile(ZIP_PATH);
    this.py.FS.unlink(ZIP_PATH);
    return { result, bytes };
  }

  // The mod's letters for an HD pack made on the update: `result` (core/app/web.py, letters) and `bytes`, the picture
  // (null when it was refused). `game` and `picture`: the game's and the pack's picture's paths.
  letters(game, picture) {
    const result = this.plain(this.web.letters(game, picture, LETTERS_PATH));
    if (!result.ok) {
      return { result, bytes: null };
    }
    const bytes = this.py.FS.readFile(LETTERS_PATH);
    this.py.FS.unlink(LETTERS_PATH);
    return { result, bytes };
  }

  // ---- the player's songs (core/app/web_songs.py): `state` is the library's list as text, kept by the page ----------

  // Loaded with the first call: a page without songs never needs it.
  songs() {
    this.songsModule ??= this.py.pyimport("core.app.web_songs");
    return this.songsModule;
  }

  // One of its functions; the arguments as Python's own values.
  songsCall(name, ...args) {
    const values = args.map((value) => this.py.toPy(value));
    try {
      return this.plain(this.songs()[name](...values));
    } finally {
      for (const value of values) value?.destroy?.();
    }
  }

  // The songs with their names in a game with `font` ("eur" or "jpn"), and those of the titles in `waiting`.
  songNames(state, font, waiting) {
    return this.songsCall("names", state, font, waiting);
  }

  songAdd(state, bytes, title, source) {
    return this.songsCall("add", state, bytes, title, source);
  }

  songRename(state, slot, title) {
    return this.songsCall("rename", state, slot, title);
  }

  songRemove(state, slot) {
    return this.songsCall("remove", state, slot);
  }

  // The library in `paths` (an earlier zip, or its files); keep(number, bytes) is given each song.
  songsOpen(paths, keep) {
    return this.songsCall("open_earlier", paths, (number, data) => {
      keep(number, data.toJs());
      data.destroy();
    });
  }

  // The songs' zip for the mod's folder `title`: its `name` and its `parts`, bytes or the number of a song, whose bytes
  // go there. `crcs`: each song's, a Map by number.
  songsPack(state, font, title, crcs) {
    return this.songsCall("pack", state, font, title, crcs);
  }

  // The bytes of WebAssembly memory in use by now (it never shrinks, so also its highest).
  memory() {
    return this.py._module?.HEAP8?.length ?? null;
  }
}
