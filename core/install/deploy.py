"""Putting the mod in a mod folder and taking it out again, without touching what is not ours.

A mod folder (`.../load/mods/<title>`, or a 3DS' `luma/titles/<title>`) we installed holds `heavenfall_mod.json`,
the marker: what was installed and every file written. Reinstalling removes the previous install's files (from
the marker) so no stale `code.ips` / `code.bin` / `exheader.bin` or old archive stays; uninstalling removes only
those. A folder with anything else in it is UNKNOWN: never touched unless the caller says `replace_unknown`.
An install made under an old name of the marker (the edition's `legacy_markers`) is still ours: it is read, updated
(the new marker replaces it) and uninstalled like any other.

The player's songs (install/songs.py) are neither ours nor foreign: no plan and no marker holds them, a folder with
nothing else counts as empty, an install keeps them and then brings the library's, and an uninstall takes them out when
the library has them all.
"""

import json
import os
import shutil
import tempfile
import time
from collections.abc import Callable
from contextlib import contextmanager
from enum import Enum
from pathlib import Path

from core import __version__
from core.app.edition import edition
from core.game.executable import titles
from core.install.hd_textures import clear_generated
from core.install.luma import mod_titles
from core.install.self_update import UpdateError, update_lock
from core.install.songs import export_songs, font_of, is_song, song_files, songs_to_remove, take_in_songs
from core.music.custom.library import Library

MARKER = edition().marker      # "heavenfall_mod.json" (game/data/curated/edition.json)
LEGACY_MARKERS = edition().legacy_markers       # the names it had before: an install marked with one is still ours
FORBIDDEN_PARTS = {"sdmc", "nand", "save", "saves", "extdata"}  # an emulator's SD card, NAND and saves
FOLDER_MOVE_WAIT = 15.0         # seconds a new mod folder's move is tried again while Windows refuses it (B384)
Progress = Callable[[int, int], None]
Stage = Callable[[str], None]


class State(Enum):
    EMPTY = "empty"      # no folder, or no file in it but the player's songs
    OURS = "ours"        # holds our marker
    UNKNOWN = "unknown"  # anything else


class UnsafeTarget(ValueError):
    """A path the installer must never write or remove."""


class ForeignContent(RuntimeError):
    """The mod folder holds files that are not ours and `replace_unknown` was not given."""


def assert_safe(mods_dir: Path, title: str | None = None) -> None:
    """Raise UnsafeTarget unless `mods_dir` is `.../load/mods/<title>` or `.../luma/titles/<title>`, the title of
    either MH4U region, outside an emulator's sdmc / nand / save folders. With `title` (the build's own) only that
    one: a USA build never goes into the European folder, nor the other way round."""
    path = Path(mods_dir).resolve()
    names = [part.lower() for part in path.parts]
    allowed = [titles.normal(title).upper()] if title else mod_titles()
    ok = path.name.upper() in allowed and len(path.parts) >= 4 and \
        (names[-3:-1] == ["load", "mods"] or names[-3:-1] == ["luma", "titles"])
    if not ok:
        raise UnsafeTarget(f"{path} is not a mod folder for {' / '.join(allowed)}")
    if FORBIDDEN_PARTS & set(names):
        raise UnsafeTarget(f"{path} is inside an emulator's SD card, NAND or save folder")


def _marker(folder: Path) -> tuple[Path, dict] | None:
    for name in (MARKER, *LEGACY_MARKERS):
        try:
            data = json.loads((Path(folder) / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("files"), list):
            return Path(folder) / name, data
    return None


def read_marker(folder: Path) -> dict | None:
    """The marker of an install of ours in `folder`: the new file, else one of the old names; None if neither."""
    found = _marker(folder)
    return found[1] if found else None


def inspect_target(folder: Path) -> State:
    folder = Path(folder)
    if not folder.is_dir():
        return State.EMPTY
    if read_marker(folder) is not None:
        return State.OURS
    songs = {folder / rel for rel in song_files(folder)}
    for root, _dirs, files in os.walk(folder):
        if any(Path(root) / name not in songs for name in files):
            return State.UNKNOWN
    return State.EMPTY


def retrying(action: Callable[[], None], seconds: float = 3.0) -> None:
    """`action` (a removal or replacement of the marker), tried again while Windows refuses it because another thread
    has the file open for a moment (the GUI reads the marker to describe the folder while a job works)."""
    end = time.monotonic() + seconds
    while True:
        try:
            return action()
        except PermissionError:
            if time.monotonic() >= end:
                raise
            time.sleep(0.02)


def write_marker(folder: Path, kind: str, files: list[str], seed: str = "", checksum: str = "",
                 settings: dict | None = None, version: str = __version__, incomplete: bool = False) -> None:
    """Write `folder`'s marker (atomically): the last thing an install does. An old marker of the folder is removed
    once the new one is in place (it lists the same files, which the new one holds). `incomplete`: files are moving;
    if the install stops here the updater rebuilds the mod, whatever `version` says."""
    data = {"kind": kind, "seed": seed, "checksum": checksum, "version": version,
            "settings": settings or {}, "files": sorted(set(files) - {MARKER, *LEGACY_MARKERS})}
    if incomplete:
        data["incomplete"] = True
    temp = Path(folder) / (MARKER + ".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    retrying(lambda: os.replace(temp, Path(folder) / MARKER))
    for name in LEGACY_MARKERS:
        if (Path(folder) / name).is_file():
            retrying((Path(folder) / name).unlink)


def _member(folder: Path, rel: str) -> Path:
    """`folder`/`rel`, refusing anything that resolves outside `folder`."""
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        raise UnsafeTarget(f"bad path in the marker: {rel!r}")
    path = Path(folder) / rel
    try:
        path.resolve().relative_to(Path(folder).resolve())
    except ValueError:
        raise UnsafeTarget(f"{rel} leads outside {folder}") from None
    return path


def _prune(folder: Path, top: Path) -> None:
    """Remove `folder` and its parents up to `top` (included) while empty."""
    top = Path(top)
    while folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()
        if folder == top:
            break
        folder = folder.parent


def _remove_files(folder: Path, rels: list[str]) -> None:
    paths = [_member(folder, rel) for rel in rels]  # every path checked before the first removal
    for path in paths:
        if path.is_file() or path.is_symlink():
            path.unlink()
    for path in paths:
        _prune(path.parent, folder)


def _move(source: Path, target: Path, rels: list[str]) -> None:
    """Move the files `rels` of the folder `source` that are there to the same paths in `target`."""
    for rel in rels:
        if (source / rel).is_file():
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            retrying(lambda rel=rel: os.replace(source / rel, target / rel))


def _put_back(target: Path, moved: list[tuple[Path, Path]], placed: list[str]) -> None:
    """Undo an install that failed while files moved, including files displaced at new paths."""
    for rel in placed:
        if (target / rel).is_file():
            (target / rel).unlink()
        _prune((target / rel).parent, target)
    for saved, dest in moved:
        dest.parent.mkdir(parents=True, exist_ok=True)
        retrying(lambda saved=saved, dest=dest: os.replace(saved, dest))


def tree_files(root: Path, *subpaths: str) -> list[tuple[Path, str]]:
    """(file, path relative to `root`) of every file under the given sub-paths of `root`, sorted."""
    out = []
    for sub in subpaths:
        base = Path(root) / sub
        if base.is_file():
            out.append((base, sub))
        elif base.is_dir():
            out += [(p, p.relative_to(root).as_posix()) for p in sorted(base.rglob("*")) if p.is_file()]
    return out


def deploy_files(plan: list[tuple[Path, str]], target: Path, kind: str, seed: str = "", checksum: str = "",
                 settings: dict | None = None, replace_unknown: bool = False, progress: Progress | None = None,
                 stage: Stage | None = None, title: str | None = None) -> None:
    """Install `plan` ((source, relative path) pairs) as the mod in `target`. Files are copied to a temp folder
    beside `target` first; the previous install's files move aside only after every copy succeeded, and come back if a
    new one cannot go in; the marker is last. `title`: the build's own title, which `target` must be named after
    (`assert_safe`). A song of the player's in `plan` is left out, and those in the folder stay."""
    plan = [(source, rel) for source, rel in plan if not is_song(rel)]
    progress = progress or (lambda done, total: None)
    stage = stage or (lambda text: None)
    target = Path(target)
    assert_safe(target, title)
    target.parent.mkdir(parents=True, exist_ok=True)
    with _target_lock(target):
        _deploy(plan, target, kind, seed, checksum, settings, replace_unknown, progress, stage)


@contextmanager
def _target_lock(target: Path):
    try:
        with update_lock(target.parent, target.name + ".heavenfall_lock"):
            yield
    except UpdateError as error:
        if error.key == "disk":
            raise error.params["reason"] from None
        raise UnsafeTarget(f"another install is using {target}. Try again when it finishes.") from None


def _keep_backup(folder: Path) -> None:
    """Set aside interrupted work when the player's files cannot safely be put back."""
    backup = tempfile.mkdtemp(prefix=folder.name + ".recovered-", dir=folder.parent)
    os.replace(folder, Path(backup) / "files")


def _deploy(plan, target, kind, seed, checksum, settings, replace_unknown, progress, stage):
    state = inspect_target(target)
    if state is State.UNKNOWN and not replace_unknown:
        raise ForeignContent(f"{target} holds files this installer did not put there")
    previous, old = _marker(target) if state is State.OURS else (None, None)
    old_files = [str(rel) for rel in old["files"]] if old else []
    rels = [rel for _, rel in plan]
    # every path checked before anything moves: into our folder, a link inside it (a player's, a tool's) would make the
    # install write, and a rollback delete, files elsewhere
    for rel in old_files + (rels if state is State.OURS else []):
        _member(target, rel)
    total = 2 * len(plan)
    temp = target.parent / (target.name + ".heavenfall_new")
    aside = target.parent / (target.name + ".heavenfall_old")
    if temp.exists():
        # A hard exit just before the first rename can leave the only copies of manual songs here.
        for rel in song_files(temp):
            dest = _member(target, rel)
            if not dest.exists() and not dest.is_symlink():
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(temp / rel, dest)
        if song_files(temp):
            _keep_backup(temp)
        else:
            shutil.rmtree(temp)
    if aside.exists():
        if not old or old.get("incomplete") or (aside / MARKER).exists():
            _keep_backup(aside)
        else:
            shutil.rmtree(aside)
    temp.mkdir(parents=True)
    discard_aside = False
    try:
        stage("Copying files")
        for done, (source, rel) in enumerate(plan, 1):
            (temp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, temp / rel)
            progress(done, total)
        stage("Installing")
        if state is not State.OURS:
            write_marker(temp, kind, rels, seed, checksum, settings)
            songs = song_files(target)
            try:
                _move(target, temp, songs)
                if target.exists():
                    shutil.rmtree(target)  # empty, or foreign and replace_unknown
                # another program (an antivirus scanning what was just copied) may hold a new file open a moment:
                # Windows refuses to move the folder meanwhile (B384)
                retrying(lambda: os.replace(temp, target), seconds=FOLDER_MOVE_WAIT)
            except BaseException:
                _move(temp, target, songs)
                raise
        else:
            # Rollback must not need space for a new marker on a full disk.
            aside.mkdir()
            discard_aside = True
            shutil.copyfile(previous, aside / MARKER)
            discard_aside = False
            moved, placed = [], []
            personal = None
            listed = set(old_files)
            try:
                write_marker(target, old.get("kind", kind), old_files + rels, old.get("seed", ""),
                             old.get("checksum", ""), old.get("settings"), version=str(old.get("version", "")),
                             incomplete=True)
                # the old files, and a file the player left at a new file's path, go aside: a failure puts them back
                for rel in old_files + [rel for rel in rels if rel not in listed]:
                    path = target / rel
                    if path.is_file() or path.is_symlink():
                        saved = aside / rel
                        if rel not in listed:  # even on success keep the player's displaced file
                            if personal is None:
                                personal = Path(tempfile.mkdtemp(prefix=target.name + ".replaced-", dir=target.parent))
                            saved = personal / rel
                        saved.parent.mkdir(parents=True, exist_ok=True)
                        retrying(lambda source=path, to=saved: os.replace(source, to))
                        moved.append((saved, path))
                for done, rel in enumerate(rels, len(plan) + 1):
                    (target / rel).parent.mkdir(parents=True, exist_ok=True)
                    retrying(lambda source=temp / rel, to=target / rel: os.replace(source, to))
                    placed.append(rel)
                    progress(done, total)
                for rel in old_files:
                    _prune((target / rel).parent, target)
                write_marker(target, kind, rels, seed, checksum, settings)
            except BaseException:
                _put_back(target, moved, placed)
                if personal is not None:
                    shutil.rmtree(personal, ignore_errors=True)
                retrying(lambda: os.replace(aside / MARKER, target / MARKER))
                discard_aside = True
                (target / (MARKER + ".tmp")).unlink(missing_ok=True)
                raise
            discard_aside = True
        progress(total, total)
    finally:
        if temp.exists() and not song_files(temp):
            shutil.rmtree(temp, ignore_errors=True)
        if discard_aside:
            shutil.rmtree(aside, ignore_errors=True)


def top_files(build_dir: Path, kind: str) -> list[tuple[Path, str]]:
    """The run's files at the top of the mod folder: the settings file and, for a randomized game, the spoiler log
    (beside the mod it describes; the logs for programs stay in the build)."""
    patterns = ("settings_*.json",) + (("spoiler_*.txt",) if kind == "randomizer" else ())
    return [(p, p.name) for pattern in patterns for p in sorted(Path(build_dir).glob(pattern))]


def install(build_dir: Path, mods_dir: Path, kind: str, seed: str = "", checksum: str = "",
            settings: dict | None = None, replace_unknown: bool = False, progress: Progress | None = None,
            stage: Stage | None = None, title: str | None = None, library: Library | None = None) -> str | None:
    """Install a run's output folder (romfs/, exefs/, exheader.bin and `top_files`) into the emulator's
    `mods_dir`, then the player's songs: `copy_songs`, whose answer comes back (the mod is in place whatever it is).
    `kind` is "install" or "randomizer"; `title` the build's own (RunResult.mod_title): the folder must be that
    one's."""
    build_dir = Path(build_dir)
    plan = tree_files(build_dir, "romfs", "exefs", "exheader.bin") + top_files(build_dir, kind)
    deploy_files(plan, mods_dir, kind, seed, checksum, settings, replace_unknown, progress, stage, title)
    return copy_songs(mods_dir, library)


def _songs_mod(mods_dir: Path) -> Path | None:
    """`mods_dir` when it gets the player's songs: an emulator's mod folder that holds our mod, not a 3DS' card."""
    assert_safe(mods_dir)
    folder = Path(mods_dir).resolve()
    return folder if folder.parent.name.lower() == "mods" and inspect_target(folder) is State.OURS else None


def copy_songs(mods_dir: Path, library: Library | None = None) -> str | None:
    """Bring an installed mod's songs to those of the player's library (default: the program's): after an install, and
    after the library changes. Only where `_songs_mod` says. The reason when it could not be done, else None."""
    folder = _songs_mod(mods_dir)
    return export_songs(folder, font_of(folder.name), library) if folder else None


def take_songs(mods_dir: Path, library: Library) -> int:
    """Add an installed mod's songs that the library lacks to it (songs.take_in_songs): how many."""
    folder = _songs_mod(mods_dir)
    return take_in_songs(folder, library) if folder else 0


def has_jukebox(mods_dir: Path) -> bool:
    """Whether the mod installed in `mods_dir` plays the player's songs: its marker does not say it has no Jukebox."""
    marker = read_marker(mods_dir) or {}
    return (marker.get("settings") or {}).get("jukebox") is not False


def uninstall(mods_dir: Path, library: Library | None = None) -> None:
    """Remove what our install put in `mods_dir` and the player's songs, when their library (default: the program's)
    has them all (and then the empty folders); foreign files stay."""
    mods_dir = Path(mods_dir)
    assert_safe(mods_dir)
    if not mods_dir.parent.exists():
        return
    with _target_lock(mods_dir):
        _uninstall(mods_dir, library)


def _uninstall(mods_dir: Path, library: Library | None) -> None:
    state = inspect_target(mods_dir)
    if state is State.UNKNOWN:
        raise ForeignContent(f"{mods_dir} was not installed by this installer")
    clear_generated(mods_dir)
    if state is State.EMPTY:
        return
    _remove_files(mods_dir, [str(rel) for rel in read_marker(mods_dir)["files"]] + songs_to_remove(mods_dir, library))
    for name in (MARKER, *LEGACY_MARKERS):
        if (mods_dir / name).is_file():
            retrying((mods_dir / name).unlink)
    _prune(mods_dir, mods_dir)
