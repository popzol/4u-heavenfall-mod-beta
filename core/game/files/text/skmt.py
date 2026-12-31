"""The embedded software keyboard's messages: "skmt" files, ARC type 0x70C56D5E (`system\\swkbd\\message\\swkbd_*` of
`system/swkbd/archive*/Common.arc`).

    0x00    magic "skmt"
    0x04    u32 version (1)
    0x08    u32 message count
    0x0C    u32 bucket count (256)
    0x10    u32 offset of the buckets (0x14)
    buckets, 0x14 each: u32 messages in it, then the offsets of its first name, style, size and text (0 in an empty one)
    names, styles, sizes, texts: a u32 per message each, in the buckets' order. A name and a text are offsets, a size
            is the text's in bytes with its zero, a style the hash of the entry of the style table (type 0x19278D07,
            the same file in every game and language), 0xFFFFFFFF without one
    the names, ASCII; the texts, UTF-16. Each starts at a multiple of 4

The game (FUN_00cfe5e0) looks a message up by its name: the bucket is `name_hash`, the name compared inside it. A name
it does not find gives an empty text.
"""

import struct
from dataclasses import dataclass

SKMT_TYPE_HASH = 0x70C56D5E
MAGIC = b"skmt"
VERSION, BUCKETS = 1, 256
HEADER, BUCKET = struct.Struct("<4s4I"), struct.Struct("<5I")
NO_STYLE = 0xFFFFFFFF


class SkmtFormatError(ValueError):
    pass


@dataclass(frozen=True)
class Message:
    text: str
    style: int = NO_STYLE


def name_hash(name: str) -> int:
    """The bucket's hash of a message's name (FUN_00cfe5e0)."""
    value = 0
    for byte in name.encode("ascii"):
        value = (value * 0x492 + byte) & 0xFFFFFFFF
    return value


def parse_skmt(data: bytes) -> dict[str, Message]:
    """The file's messages by name, in its order."""
    if len(data) < HEADER.size:
        raise SkmtFormatError("not a keyboard message file")
    magic, version, count, buckets, first = HEADER.unpack_from(data)
    if magic != MAGIC or version != VERSION:
        raise SkmtFormatError("not a keyboard message file")
    out: dict[str, Message] = {}
    try:
        for index in range(buckets):
            held, *columns = BUCKET.unpack_from(data, first + index * BUCKET.size)
            for place in range(held):
                name_at, style, size, text_at = (struct.unpack_from("<I", data, at + 4 * place)[0] for at in columns)
                name = data[name_at:data.index(b"\0", name_at)].decode("ascii")
                if text_at + size > len(data):
                    raise SkmtFormatError(f"{name}: the text runs past the end of the file")
                text = data[text_at:text_at + size].decode("utf-16le").rstrip("\0")
                out[name] = Message(text, style)
    except (struct.error, ValueError) as error:
        raise SkmtFormatError(f"broken keyboard message file: {error}") from error
    if len(out) != count:
        raise SkmtFormatError(f"{len(out)} messages, {count} announced")
    return out


def build_skmt(messages: dict[str, Message]) -> bytes:
    """A file with `messages`; those of one bucket keep their order."""
    held: list[list[str]] = [[] for _ in range(BUCKETS)]
    for name in messages:
        held[name_hash(name) % BUCKETS].append(name)
    order = [name for bucket in held for name in bucket]
    count = len(order)
    columns = HEADER.size + BUCKETS * BUCKET.size
    out = bytearray(HEADER.pack(MAGIC, VERSION, count, BUCKETS, HEADER.size))
    place = 0
    for bucket in held:
        starts = [columns + 4 * (count * column + place) for column in range(4)] if bucket else [0] * 4
        out += BUCKET.pack(len(bucket), *starts)
        place += len(bucket)
    strings = bytearray()
    first = columns + 16 * count

    def added(raw: bytes) -> int:
        strings.extend(bytes(-len(strings) % 4))
        strings.extend(raw)
        return first + len(strings) - len(raw)

    names = [added(name.encode("ascii") + b"\0") for name in order]
    raws = [messages[name].text.encode("utf-16le") + b"\0\0" for name in order]
    texts = [added(raw) for raw in raws]
    out += struct.pack(f"<{4 * count}I", *names, *(messages[name].style for name in order), *map(len, raws), *texts)
    return bytes(out + strings)
