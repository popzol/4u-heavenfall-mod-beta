"""Render Heavenfall Japanese for MH4U. Only this offline tool needs Pillow and fontTools.

Run python tools/build/build_japanese_glyphs.py BIZUDGothic-Bold.ttf
Source (version 1.05, OFL 1.1, with OFL.txt beside glyphs.bin):
https://github.com/googlefonts/morisawa-biz-ud-gothic/tree/38953aa0afd6937b9caa899e18f4550db7298d69/fonts/ttf
Rasterizer: Pillow 12.0.0, FreeType 2.14.1.
"""

import argparse
import hashlib
import struct
import sys
import zlib
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.game.files.gui import tex  # noqa: E402

SHA256 = "98a528b6b638463041968783cc0f63adaf4cdc26f5398afed68bab712d1113f3"
OUTPUT = ROOT / "core/interface/japanese_text/glyphs.bin"


def repertoire() -> set[int]:
    """JIS X 0208 rows 1–84, JIS X 0201 kana, and Windows-31J aliases and name variants (no private rows)."""
    jis = {ord(c) for row in range(0x21, 0x75) for col in range(0x21, 0x7F)
           for c in (b"\x1b$B" + bytes([row, col])).decode("iso2022_jp", "ignore")}
    if len(jis) != 6879:
        raise ValueError("incomplete JIS X 0208 mapping")
    windows = {ord(c) for lead in (*range(0x81, 0xA0), *range(0xE0, 0xF0)) for trail in range(0x40, 0xFD)
               if len(c := bytes([lead, trail]).decode("cp932", "replace")) == 1 and c != "\ufffd"}
    return jis | windows | set(range(0xFF61, 0xFFA0))


def cell(font, code: int) -> bytes:
    """One 16 × 16 A4 cell in four 8 × 8 tiles. Keep one clear texel even on the right of a half-width glyph."""
    step = 7 if 0xFF61 <= code <= 0xFF9F else 14
    mask = Image.new("L", (step * 8, 112))
    ImageDraw.Draw(mask).text((step * 4, 99), chr(code), 255, font=font, anchor="ms")
    pixels = mask.resize((step, 14), Image.Resampling.LANCZOS)
    out = bytearray(128)
    for y in range(1, 15):
        for x in range(1, step + 1):
            i = (y // 8 * 2 + x // 8) * 64 + tex.MORTON_INDEX[x % 8, y % 8]
            out[i // 2] |= round(pixels.getpixel((x - 1, y - 1)) / 17) << (4 * (i & 1))
    if not any(out) and code != 0x3000:
        raise ValueError(f"blank glyph U+{code:04X}")
    return bytes(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    path = parser.parse_args().font
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        parser.error("expected BIZUDGothic-Bold.ttf version 1.05 from the pinned revision")
    codes = repertoire()
    with TTFont(path) as source:
        if missing := codes - source.getBestCmap().keys():
            parser.error(f"missing codes: {sorted(missing)}")
    font = ImageFont.truetype(path, 112, layout_engine=ImageFont.Layout.BASIC)
    bank = b"".join(struct.pack("<H", code) + cell(font, code) for code in sorted(codes))
    OUTPUT.write_bytes(zlib.compress(bank, 9))
    print(f"{len(codes)} glyphs, {OUTPUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
