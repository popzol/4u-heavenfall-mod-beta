"""Heavenfall Japanese (OFL.txt). Add kana to MH4U's font and put the rest in the unloadable font."""

import struct
import zlib
from collections.abc import Callable
from pathlib import Path

from core.game.files import game_layout
from core.game.files.arc import Arc, ArcEntry, parse_arc, write_arc
from core.game.files.gui import lfd, tex
from core.interface.font import blank_glyphs
from core.interface.japanese_text import font, kana, keyboard, keyboard_files, letters

BANK = Path(__file__).with_name("glyphs.bin")
CELL = struct.Struct("<H128s")  # UTF-16 code, four A4 tiles (tools/build/build_japanese_glyphs.py)
PAGES = (font.ADDED, r"lyt\font\font_jpn_00_AM_NOMIP", r"lyt\font\font_jpn_01_AM_NOMIP")


def _pages(like: ArcEntry, existing: set[int]):
    """The first added page stays loaded. The other two share one archive across languages."""
    base = tex.parse_tex(like.data)
    pages = [font._page(base, size) for size in (font.KANA_SIZE, (1024, 1024), (1024, 1024))]
    resident, extra = [], []
    labels = kana.messages(keyboard_files.ROMAJI)
    required = set(map(ord, keyboard.SUGGESTED + keyboard_files.LANGUAGES["ja"] +
                       "".join(message.text for message in labels.values()))) - existing - {10}
    # Keep two half-width kana in each 16-pixel cell. Their ninth column and first column are transparent.
    # Leave room for the last column of each row. Two rows of 30 and three more kana take 34 cells.
    full = 34
    for code, pixels in CELL.iter_unpack(zlib.decompress(BANK.read_bytes())):
        if code in existing:
            continue
        half = 0xFF61 <= code <= 0xFF9F
        if half:
            records, number = resident, 0
            line, column = divmod(code - 0xFF61, 30)
            slot = line * 16 + column // 2
        elif 0x3041 <= code <= 0x30FF or code in required:
            records, number = resident, 0
            slot = full
            full += 1
        else:
            number, slot = divmod(len(extra), 64 * 64)
            records, number = extra, number + 1
        page = pages[number]
        y, x = divmod(slot * 16, page.width)
        y *= 16
        if half and column % 2:
            x += 8
        if y + 16 > page.height:
            raise lfd.LfdFormatError(f"Japanese font page full at U+{code:04X}")
        # Two adjacent 8 × 8 tiles per row. The second row is one page stride below the first.
        for row in (0, 1):
            at = tex.HEADER_SIZE + font._index(page.width, x, y + row * 8) // 2
            size = 32 if half else 64
            page.raw[at:at + size] = pixels[row * 64:row * 64 + size]
        step = 7 if half else 14
        records.append((code, struct.pack("<5I", code, (number + 1) | x << 8 | y << 20,
                                          (step + 2) | 16 << 12, step, 0)))
    if missing := required - {code for code, _ in resident}:
        raise lfd.LfdFormatError(f"missing keyboard glyphs: {sorted(missing)}")
    return [ArcEntry(name, tex.TEX_TYPE_HASH, p.to_bytes(), like.flags)
            for name, p in zip(PAGES, pages, strict=True)], resident, extra


def font_files(read: Callable[[str], bytes]) -> dict[str, bytes]:
    """Keep the original page and records (including both copies of * and ~) and all preceding interface edits."""
    layout = game_layout.MH4U
    first, *rest = layout.lang_arcs("core_common.arc")
    arc = parse_arc(read(first))
    entry, (own,) = font._font(arc, layout)
    base = [(g.code, r) for g, r in font._records(entry.data)]
    pages, kana, extra = _pages(own, {code for code, _ in base})
    names = [own.name, font.ADDED]
    resident = font._build(entry.data, base + kana, names)
    full = font._build(entry.data, base + kana + extra, names + list(PAGES[1:]))
    # The same blank cells in both fonts, even when an HD pack covers the original page.
    full = blank_glyphs.moved_blank_glyphs(full, {0: tex.parse_tex(own.data)})
    second = ArcEntry(letters.FONT, lfd.LFD_TYPE_HASH, full, entry.flags)
    files = {letters.ARCHIVE: write_arc(Arc(arc.version, [*pages[1:], second]))}
    original = entry.data
    for path in (first, *rest):
        if path != first:
            arc = parse_arc(read(path))
            entry, _ = font._font(arc, layout)
            if entry.data != original:
                raise lfd.LfdFormatError(f"unexpected MH4U font in {path}")
        entry.data = resident
        arc.entries.insert(arc.entries.index(entry), pages[0])
        files[path] = write_arc(arc)
    return files
