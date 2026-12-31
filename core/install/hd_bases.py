"""The missing whole of a texture an HD pack has only a smaller level's picture of (B962).

The emulator names a picture after the hash of one level of a texture. A pack drawn for one texture can so hit the
second level of another, the same art at twice the size, and have no picture of its first. Citra then makes the HD
texture at the smaller picture's size and leaves the first level and the rest unfilled: stripes of whatever the video
memory held show on the ground. With a picture of the first level too, only that one is drawn. `add_bases` writes it:
the pack's own smaller picture, the same art, under the whole texture's name; or, for a level so small that its picture
is blurred, the game's own texture.

generated/hd_bases.json (tools/build/build_hd_bases.py) lists the textures; a pack that has not the smaller picture, or
has the whole one, gets nothing.
"""

import json
import logging
import os
import shutil
from collections.abc import Callable
from pathlib import Path

from core.game.data.paths import GENERATED_DIR
from core.game.files.arc import parse_arc
from core.game.files.gui.tex import TEX_TYPE_HASH, parse_tex

BASES_FILE = GENERATED_DIR / "hd_bases.json"

log = logging.getLogger(__name__)


def _copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".tmp")
    shutil.copyfile(source, partial)
    os.replace(partial, target)


def _texture_of(archive: bytes, name: str):
    found = {entry.name: entry.data for entry in parse_arc(archive).entries if entry.type_hash == TEX_TYPE_HASH}
    return parse_tex(found[name])


def add_bases(pictures: dict[int, Path], read: Callable[[str], bytes], generated: Path, upside_down: bool,
              path: Path = BASES_FILE) -> list[Path]:
    """The pictures written in `generated` (or right there already) for a pack with the old naming, whose `pictures`
    are {hash: file}; `read`: a file of the game."""
    from core.install.hd_textures import READ_ERRORS, _flip, _is_current, _write

    written = []
    for name, row in json.loads(Path(path).read_text(encoding="utf-8"))["bases"].items():
        small = pictures.get(int(row["small"], 16))
        if small is None or int(name.split("_")[2], 16) in pictures:
            continue
        target = generated / f"{name}.png"
        try:
            if _is_current(target, [small]):
                pass
            elif "archive" not in row:
                _copy(small, target)
            else:
                texture = _texture_of(read(row["archive"]), row["texture"])
                rgba = texture.get_rgba()
                _write(target, texture.width, texture.height, _flip(rgba, texture.width) if upside_down else rgba)
        except READ_ERRORS as error:
            log.warning("HD texture pack: the whole of %s was left out: %s", small.name, error)
            continue
        written.append(target)
    return written


__all__ = ["BASES_FILE", "add_bases"]
