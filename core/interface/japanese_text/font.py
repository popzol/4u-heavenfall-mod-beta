"""Join the two games' layout fonts without moving the base game's pages: in MH4U a
small page of what the Japanese keyboard shows, always in memory, and a second font with everything in an archive of
its own, which letters.py puts in and out; in MH4G the accents in the game's archive."""

import struct
from collections.abc import Callable

from core.game.executable.romfs import RomFS
from core.game.files import game_layout
from core.game.files.arc import Arc, ArcEntry, parse_arc, write_arc
from core.game.files.gui import lfd, tex
from core.interface.font import blank_glyphs
from core.interface.japanese_text import keyboard, keyboard_files, letters

ADDED = r"lyt\font\font_jpn_02_AM_NOMIP"        # the page the mod adds to the game's own font
# With one transparent texel on all sides the accents need over 128² texels. Six rows fit in 256 x 128.
ACCENTS_SIZE = 256, 128
# The keyboard's page: the kana a key writes, those of half the width that the bar of words offers, and what the keys
# say. Cell by cell as in MH4G's pages, whose cells have a clear border, they fill its 16 rows: the six kana that no
# key and no word gives are left to the second font.
KANA_SIZE = 256, 256
KANA = {*range(0x3041, 0x30FF), *range(0xFF61, 0xFFA0)} - set(map(ord, "ゐゑヰヱヽヾ"))
SPACE_SIGN = r"system\swkbd\tga_out\KtpCharSpace_AM_NOMIP"     # the phone keys' picture of a space, 16 x 16


def _font(arc: Arc, layout: game_layout.GameLayout) -> tuple[ArcEntry, list[ArcEntry]]:
    fonts = {e.name: e for e in arc.entries if e.type_hash == lfd.LFD_TYPE_HASH}
    pages = {e.name: e for e in arc.entries if e.type_hash == tex.TEX_TYPE_HASH}
    entry = fonts[layout.font_entry()]
    return entry, [pages[name] for name in lfd.page_names(entry.data)]


def _index(width: int, x: int, y: int) -> int:
    """A4 texel index, two texels per byte, low nibble first."""
    tile = tex.TILE
    return ((y // tile) * (width // tile) + x // tile) * tile * tile + tex.MORTON_INDEX[x % tile, y % tile]


def _copy(page: tex.Tex, glyph: lfd.Glyph, target: tex.Tex, x: int, y: int) -> None:
    if page.format != tex.A4 or target.format != tex.A4 or x + glyph.width > target.width \
            or y + glyph.height > target.height:
        raise lfd.LfdFormatError(f"cannot place U+{glyph.code:04X} at {x}, {y} in an A4 page")
    for row in range(glyph.height):
        for col in range(glyph.width):
            i = _index(page.width, (glyph.x + col) % page.width, (glyph.y + row) % page.height)
            value = (page.raw[tex.HEADER_SIZE + i // 2] >> (4 * (i & 1))) & 15
            j = _index(target.width, x + col, y + row)
            target.raw[tex.HEADER_SIZE + j // 2] |= value << (4 * (j & 1))


def _records(font: bytes) -> list[tuple[lfd.Glyph, bytes]]:
    start, = struct.unpack_from("<I", font, lfd.TABLES_AT)
    out = []
    for glyph in lfd.glyphs(font):
        at = start + glyph.index * lfd.GLYPH_SIZE
        out.append((glyph, font[at:at + lfd.GLYPH_SIZE]))
    return out


def _build(font: bytes, records: list[tuple[int, bytes]], names: list[str]) -> bytes:
    """Preserve the base header, page defaults and trailing table. Rebase the offsets of all three tables and names."""
    start, pages, tail = struct.unpack_from("<3I", font, lfd.TABLES_AT)
    out = bytearray(font[:start])
    # Stable: the two * and two ~ of MH4U have separate cells in the update's HD recut.
    for _, record in sorted(records, key=lambda pair: pair[0]):
        out += record
    table = len(out)
    out += font[pages:pages + lfd.PAGE_SIZE] * len(names)
    for index, name in enumerate(names):
        struct.pack_into("<I", out, table + index * lfd.PAGE_SIZE + 4, len(out))
        out += name.encode("ascii") + b"\0"
        out += bytes(-len(out) % 4)
    struct.pack_into("<2I", out, lfd.COUNTS_AT, len(records), len(names))
    struct.pack_into("<3I", out, lfd.TABLES_AT, start, table, len(out))
    return bytes(out + font[tail:])


def _page(like: tex.Tex, size: tuple[int, int]) -> tex.Tex:
    """An empty A4 page with the header of another."""
    header = bytearray(like.raw[:tex.HEADER_SIZE])
    struct.pack_into("<I", header, 8, 1 | size[0] << 6 | size[1] << 19)
    return tex.parse_tex(bytes(header) + bytes(size[0] * size[1] // 2))


def _with_kana(raw: bytes, layout: game_layout.GameLayout, source: ArcEntry, pages: list[ArcEntry],
               keys: bytes) -> bytes:
    """MH4U's archive with the page of what the Japanese keyboard shows without the second font (keyboard_files
    `letters_shown`) after the game's own, which stays as it is. `keys`: MH4G's keyboard archive."""
    arc = parse_arc(raw)
    entry, own = _font(arc, layout)
    base = _records(entry.data)
    codes = {g.code for g, _ in base}
    wanted = {*KANA, *map(ord, keyboard.SUGGESTED + keyboard_files.letters_shown(keys))} - codes
    textures = [tex.parse_tex(p.data) for p in pages]
    cells = [(g, r, textures[g.page]) for g, r in _records(source.data) if g.code in wanted]
    sign = tex.parse_tex(next(e.data for e in parse_arc(keys).entries if e.name == SPACE_SIGN))
    size = sign.width, sign.height
    space = ord(keyboard_files.SPACE)               # as wide as a whole letter, with its advance
    record = struct.pack("<5I", space, 0, size[0] | size[1] << 12, size[0] - 2, 0)
    cells.append((lfd.Glyph(0, space, 0, 0, 0, *size, size[0] - 2), record, sign))

    target = _page(textures[0], KANA_SIZE)
    records = [(g.code, r) for g, r in base]
    x = y = 0
    for g, r, page in sorted(cells, key=lambda cell: (-cell[0].width, cell[0].code)):
        if x + g.width > target.width:
            x, y = 0, y + size[1]
        _copy(page, g, target, x, y)
        records.append((g.code, r[:4] + struct.pack("<I", len(own) | x << 8 | y << 20) + r[8:]))
        # Half-width kana have a transparent column on both sides. Share the border between neighbours
        # so the language menu fits the same resident page even without the second font.
        x += g.width - (g.width == 9)
    added = ArcEntry(ADDED, tex.TEX_TYPE_HASH, target.to_bytes(), pages[0].flags)
    entry.data = _build(entry.data, records, [p.name for p in own] + [ADDED])
    arc.entries.insert(arc.entries.index(entry), added)
    return write_arc(arc)


def _extend(raw: bytes, layout: game_layout.GameLayout, source: ArcEntry, pages: list[ArcEntry]) -> bytes:
    arc = parse_arc(raw)
    entry, own = _font(arc, layout)
    base = _records(entry.data)
    codes = {g.code for g, _ in base}
    extra = [(g, r) for g, r in _records(source.data) if g.code not in codes]
    if not extra:
        return raw

    # MH4G's first cell on page 1 (珣) starts at (-1, -1), stored as (4095, 4095). Recut the wrapped cell
    # into the added page. Both games keep their own textures intact.
    japanese = extra if layout.western else base
    last = pages[-1] if layout.western else own[-1]
    jp = tex.parse_tex(last.data)
    recut = [(g, jp) for g, _ in japanese if (g.x, g.y) == (lfd.FIELD, lfd.FIELD)]
    if layout.western:
        target = jp
        added, name = pages[:-1], last.name
        y = max(g.y + g.height for g, _ in japanese if g.page == 1 and g.y != lfd.FIELD) + 1
        extra = [(g, r[:4] + bytes([g.page + len(own)]) + r[5:]) for g, r in extra]
    else:
        latin = tex.parse_tex(pages[0].data)
        target = _page(latin, ACCENTS_SIZE)
        added, name = [], ADDED
        y = 1
        recut.extend((g, latin) for g, _ in extra)

    cells = {}
    x, height = 1, 0
    for g, page in sorted(recut, key=lambda pair: -pair[0].height):
        if x + g.width >= target.width:
            x, y, height = 1, y + height + 2, 0
        _copy(page, g, target, x, y)
        cells[g.code] = struct.pack("<I", len(own) + len(added) | x << 8 | y << 20)
        x += g.width + 2
        height = max(height, g.height)
    records = [(g.code, r[:4] + cells[g.code] + r[8:] if g.code in cells else r) for g, r in base + extra]
    added.append(ArcEntry(name, tex.TEX_TYPE_HASH, target.to_bytes(), last.flags))
    entry.data = _build(entry.data, records, [p.name for p in own + added])
    index = arc.entries.index(entry)
    arc.entries[index:index] = added
    return write_arc(arc)


def _letters(raw: bytes, layout: game_layout.GameLayout, source: ArcEntry, pages: list[ArcEntry]) -> bytes:
    """The archive of MH4U's second font (letters.py): the font of both games without the pages of the first one (`raw`,
    with the keyboard's page), which are in memory and found by their names."""
    # As core_common.arc would be with the letters: the blank characters' cells move the same way (blank_glyphs)
    arc = parse_arc(blank_glyphs.font_arc(_extend(raw, layout, source, pages)))
    entry, textures = _font(arc, layout)
    entry.name = letters.FONT
    own = len(_font(parse_arc(raw), layout)[1])
    arc.entries[:] = [*textures[own:], entry]       # the loader reads them in order: the font finds its pages in
    return write_arc(arc)


def letters_size(raw: bytes) -> int:
    """What the archive's files take of memory once loaded, without the heap's own headers."""
    return sum(len(entry.data) for entry in parse_arc(raw).entries)


def font_files(read: Callable[[str], bytes], other: RomFS) -> dict[str, bytes]:
    """The files with the other game's letters. read gives each file as edited so far. other is the validated second
    game's RomFS, without overlays.
    MH4U: every language's common archive with the keyboard's page, and the letters' own archive, from any of them, as
    their fonts are the same.
    MH4G: the current layout's common archives with the accents. Call before blank_glyphs.font_files."""
    layout = game_layout.current()
    donor = game_layout.MH4G if layout.western else game_layout.MH4U
    source, pages = _font(parse_arc(other.read_base(donor.lang_arcs("core_common.arc")[0])), donor)
    paths = layout.lang_arcs("core_common.arc")
    if layout.western:
        keys = other.read_base(keyboard_files.COMMON.format(region=""))
        files = {path: _with_kana(read(path), layout, source, pages, keys) for path in paths}
        return files | {letters.ARCHIVE: _letters(files[paths[0]], layout, source, pages)}
    return {path: _extend(read(path), layout, source, pages) for path in paths}
