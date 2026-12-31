"""MH XX's distance curves in a sound request, under the numbers MH4U holds them by, and the curves by which its
priority falls with the distance, which MH4U lacks (curated/xx_sound_curves.json).

Every converter of MH XX's sounds uses the first: the Palico weapons' (equipment/mhgen/sound.py) and those of the
edition that has them. The second is the ported monsters'.
"""

import json
import struct
from functools import cache

from core.game.data.paths import CURATED_DIR

REQUEST_CURVES = 0x38            # two i32: the two outputs' curve entries
REQUEST_DRY = 0x24               # f32: the record's dry level in dB
SILENT_DB = -96                  # from here down the engine's factor is 0
CURVE_SET = 0x0ECD7DF4           # the type of the file that holds the curves, `sound\\initial`


@cache
def _table() -> dict:
    return json.loads((CURATED_DIR / "xx_sound_curves.json").read_text(encoding="utf-8"))


@cache
def curve_pairs() -> dict[int, tuple[int, float]]:
    return {int(xx): (pair["curve"], pair["dry_db"]) for xx, pair in _table()["curves"].items()}


def distance_factor(curves: bytes, entry: int, send: bool, distance: float) -> float:
    """The factor of a curve file's `entry` (its dry or its send curve) at a distance from the listener, as the engines
    read it (MH4U 0xCE005C / 0xCDFF88, MH XX 0x93B36C): 1.0 for no curve."""
    entries, count = struct.unpack_from("<II", curves, 8)
    if not 0 <= entry < entries:
        return 1.0
    number, = struct.unpack_from("<h", curves, 16 + 8 * entry + (4 if send else 2))
    if not 0 <= number < count:
        return 1.0
    at, = struct.unpack_from("<I", curves, 16 + 8 * entries + 4 * number)
    if curves[:4] == b"SCST":       # MH4U's: two point lists, the second for a listener's other side
        points, _, reach, start, _, end, _ = struct.unpack_from("<2I5f", curves, at)
        at += 28
    else:
        points, reach, start, end = struct.unpack_from("<I3f", curves, at)
        at += 16
    if distance >= reach:
        return end
    x, before, after = distance / reach, (0.0, start), (1.0, end)
    for i in range(points):
        point = struct.unpack_from("<2f", curves, at + 8 * i)
        if x < point[0]:
            after = point
            break
        before = point
    return before[1] + (x - before[0]) / (after[0] - before[0]) * (after[1] - before[1])


def mh4u_curves(record: bytearray) -> None:
    """Name MH4U's entries for the XX curves that MH4U's `sound\\initial` holds under other numbers, in the first bytes
    of a request record that both games share (docs/bugs/ B720, B721). MH4U's 62 and 63 rise with the distance, and its
    19 and 36 are empty, so the sounds that name them never faded. Every other number is the same curve in both games,
    or each game's own tuning of it."""
    pairs = curve_pairs()
    dry, send = struct.unpack_from("<ii", record, REQUEST_CURVES)
    if dry in pairs:
        level, = struct.unpack_from("<f", record, REQUEST_DRY)
        struct.pack_into("<f", record, REQUEST_DRY, level + pairs[dry][1])
    struct.pack_into("<ii", record, REQUEST_CURVES, *(pairs[n][0] if n in pairs else n for n in (dry, send)))


@cache
def priority_curves() -> dict[int, tuple[float, list[list[float]]]]:
    """MH XX's curves of a sound's priority by the number that a record's byte +0x4A gives (docs/bugs/ B983): the
    distance of the last point, and the points, each a part of it and the factor there."""
    return {int(number): (curve["reach"], curve["points"]) for number, curve in _table()["priority"].items()}
