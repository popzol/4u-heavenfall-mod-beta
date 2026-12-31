"""Build the exact-reading index from SudachiDict Small and the project's hunting vocabulary.

Run python tools/build/build_kanji.py [small_lex.zip]. No game or dictionary SDK required.
The normal mod builder uses the finished index offline. Rebuild glyphs.bin before changing its repertoire.
"""

import argparse
import csv
import hashlib
import io
import re
import struct
import urllib.request
import zipfile
import zlib
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEST = HERE.parents[1] / "core/interface/japanese_text"
VERSION = "20261015"
SOURCE = f"https://d2ej7fkh96fzlu.cloudfront.net/sudachidict-raw/v0/{VERSION}/small_lex.zip"
SHA256 = "e14eb78decd7b059218735738a626c618388da3f1faedb62e5509a1ca1657041"
OUTPUT = DEST / "kanji.bin"
KANA = re.compile("[ァ-ヶー]{1,16}")
SURFACE = re.compile("[ぁ-ゖァ-ヶー一-鿿々]{1,14}")
KANJI = re.compile("[一-鿿]")
LIMITS = {"人名": 22000, "地名": 16000, "一般": 85000}
BUCKETS = 4096
MAX_PAGE = 640
MAX_WORDS = 6
SLOT = struct.Struct("<III")
MAGIC = 0x4B310000


def rows(raw):
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError(f"expected unmodified SudachiDict Small v0 {VERSION}, SHA-256 {SHA256}")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive, archive.open("small_lex.csv") as data:
        yield from csv.reader(io.TextIOWrapper(data, encoding="utf-8", newline=""))


def vocabulary(raw, glyphs):
    """Cost is comparable within a class. Ignore zero-cost fallback symbols and prefer standard spellings."""
    choices = {kind: {} for kind in LIMITS}
    for row in rows(raw):
        word, kana = row[4], row[11]
        if (row[5] not in ("名詞", "動詞", "形容詞", "形状詞", "副詞", "感動詞", "代名詞", "連体詞")
                or not KANA.fullmatch(kana) or not SURFACE.fullmatch(word) or not KANJI.search(word)
                or not glyphs.issuperset(word)):
            continue
        cost = int(row[3])
        if cost == 0:
            continue
        group = row[7] if row[6] == "固有名詞" and row[7] in ("人名", "地名") else "一般"
        # The normalized spelling and the dictionary form are useful without sentence context.
        score = cost + 2000 * (word != row[12]) - min(3, len(word) - 1) * 450
        if row[5] in ("動詞", "形容詞"):
            score += -3200 if row[10].startswith("終止") else 1400
        elif row[5] in ("形状詞", "副詞", "代名詞"):
            score -= 1500
        if group == "一般":
            # Prefer the common JIS first-level characters over uncommon variants.
            score += 1900 * any(c.encode("cp932")[0] >= 0x98 for c in word)
        key = kana, word
        choices[group][key] = min(score, choices[group].get(key, score))
    pairs = defaultdict(dict)
    for group, records in choices.items():
        rank = sorted(records, key=lambda pair: (records[pair], pair))
        for kana, word in rank[:LIMITS[group]]:
            reading = "".join(chr(ord(c) - 96) if c != "ー" else c for c in kana)
            score = records[kana, word] + (0 if group == "一般" else 1300)
            pairs[reading][word] = min(score, pairs[reading].get(word, score))
    return pairs


def hunting():
    """Each line starts with a class, then reading=word pairs. Expand short requests and polite verb forms."""
    endings = {
        "word": [("", "")],
        "action": [(s, s) for s in ("", "する", "します", "しました", "しよう", "しましょう", "して", "してください",
                                    "できます", "しませんか")] + [("ちゅう", "中")],
        "stem": [(s, s) for s in ("", "ます", "ました", "ません", "ませんか", "ましょう", "たい", "たいです")],
        "ask": [(s, s) for s in ("", "ね", "ください", "くれますか", "もいいですか", "ほしいです")],
        "item": [("", ""), ("ください", "ください"), ("あります", "あります"), ("ありますか", "ありますか"),
                 ("おねがいします", "お願いします")],
        "place": [("", ""), ("にいます", "にいます"), ("にいきます", "に行きます"), ("にいこう", "に行こう")],
        "say": [("", ""), ("です", "です"), ("ですね", "ですね"), ("でした", "でした"), ("ですか", "ですか")],
    }
    for line in (HERE / "kanji_hunting.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        kind, *items = line.split()
        for item in items:
            key, text = item.split("=")
            for kana, word in endings[kind]:
                yield key + kana, text + word


def checksum(data):
    h = 2166136261
    for byte in data:
        h = ((h ^ byte) * 16777619) & 0xFFFFFFFF
    return h


def encode(reading):
    if not re.fullmatch("[ぁ-ゖー]{1,24}", reading):
        raise ValueError(reading)
    return bytes(ord(c) - 0x3000 for c in reading)


def pack(pairs):
    pages = [bytearray() for _ in range(BUCKETS)]
    for reading, ranked in sorted(pairs.items()):
        key = encode(reading)
        page = pages[checksum(key) % BUCKETS]
        words = sorted(ranked, key=lambda word: (ranked[word], word))[:MAX_WORDS]
        page.extend((len(key), len(words)))
        page.extend(key)
        for word in words:
            page.append(len(word))
            page.extend(word.encode("utf-16le"))
    directory = bytearray()
    offset = SLOT.size * BUCKETS
    for i, page in enumerate(pages):
        page.extend(struct.pack("<I", checksum(page)))
        if len(page) > MAX_PAGE:
            raise ValueError(f"page {i} is too long ({len(page)} bytes)")
        directory.extend(SLOT.pack(MAGIC | i, offset, len(page)))
        offset += len(page)
    return bytes(directory) + b"".join(pages)


def build(raw):
    glyphs = {chr(code) for code, in struct.iter_unpack("<H128x", zlib.decompress((DEST / "glyphs.bin").read_bytes()))}
    pairs = vocabulary(raw, glyphs)
    for reading, word in hunting():
        if not 1 <= len(word) <= 16 or not glyphs.issuperset(word):
            raise ValueError((reading, word, set(word) - glyphs))
        pairs[reading][word] = -50000
    return pack(pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.archive:
        raw = args.archive.read_bytes()
    else:
        with urllib.request.urlopen(SOURCE, timeout=60) as response:
            raw = response.read(16 * 1024 * 1024)
    data = build(raw)
    if args.check:
        if data != OUTPUT.read_bytes():
            raise SystemExit("kanji.bin differs")
    else:
        OUTPUT.write_bytes(data)
    print(f"{OUTPUT.name} {len(data):,} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
