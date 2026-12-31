"""Guild Card category emblems, touch areas and the optional medal scroll."""
import json
import math
import struct

from core.game.files.gui.lyt import Layout, PaneKind, name_hash

GRID = "ui502_kunshou_top"
DETAIL = "ui502_kunshou_naka"


def _tiles(layout: Layout):
    # The game's local coordinates increase to the left and up. File order differs from display order.
    tiles = sorted((p for p in layout.find(GRID).children if p.kind == PaneKind.BOUNDARY),
                   key=lambda p: p.position[::-1], reverse=True)
    if (len(tiles) != 6 or len({p.name for p in tiles}) != 6 or len({p.size for p in tiles}) != 1
            or len({p.position for p in tiles}) != 6 or len({p.position[0] for p in tiles}) != 3
            or len({p.position[1] for p in tiles}) != 2):
        raise ValueError(f"{GRID}: expected a 3 by 2 grid of equal touch areas")
    return tiles


def awards_table(layout: Layout, screen: int, index: dict[str, int]) -> tuple[bytes, tuple[int, int]]:
    """Return the category table and the two hashes the frame must find outside the placement index."""
    from core.interface.button_icons.art import SHEET_CELLS, SHEET_SIZE
    from core.interface.single_screen.layout.single_screen import SETTINGS_FILE
    settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    glow = settings["awards"]["glow"]
    frames = glow["frames"]
    if frames < 2 or frames & (frames - 1):
        raise ValueError("the Awards pulse needs a power of two frames")
    data = bytearray(struct.pack("<4I", screen, index[GRID], index[DETAIL], frames - 1))
    hint = settings["card_info"]["hint"]
    names = ("ui505_10P", "ui505_paper_all", "ui505_guild_bg", hint["group"], hint["group"] + "_icon")
    # The existing Toggle Display hint crops a one-pixel border from the button cell.
    x, y, _, _ = SHEET_CELLS["A"]
    hashes = [name_hash(n) for n in names]
    data += struct.pack("<5I4f", *hashes, *hint["icon"]["region"][:2],
                        (x + 1) / SHEET_SIZE[0], (y + 1) / SHEET_SIZE[1])
    for tile in _tiles(layout):
        category = layout.find(tile.name.replace("ui502_b_", "ui502_"))
        mark, = (p for p in category.children if p.name.startswith("ui502_mark"))
        wings, = (p for p in category.children if p.name.startswith("ui502_hane"))
        feathers = wings.children[:3]
        if (len(feathers) != 3 or any(not p.name.startswith(wings.name + "_") for p in feathers)
                or len(set(mark.colors)) != 1 or len({c for p in feathers for c in p.colors}) != 1):
            raise ValueError(f"{category.name}: unexpected Awards emblem")
        data += struct.pack("<4I", *(name_hash(p.name) for p in (tile, category, mark, wings)))
        data += bytes(mark.colors[0]) + bytes(feathers[0].colors[0])
    for i in range(frames):
        light = (1 + math.cos(math.tau * i / frames)) / 2
        data += bytes(round(a + (b - a) * light) for a, b in zip(glow["low"], glow["high"], strict=True))
    return bytes(data), (hashes[0], hashes[3])  # award_names.scroll and .hint
