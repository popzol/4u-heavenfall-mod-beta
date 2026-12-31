"""The Palico pieces with ids past the game's count: their
place in the tables, their marks in the save, and the save written without them."""

from core.equipment.exclusives.pieces import TABLES, Piece, pieces_for
from core.equipment.new_gear import felyne_data
from core.equipment.new_gear.new_felyne import add_felyne_gear, hole
from core.game.executable.code_space import CodeSpaceError, Layout
from core.gameplay.felyne_save.felyne_save import patch_felyne_save


def _past(base: str) -> dict[str, list[Piece]]:
    pieces = [p for p in pieces_for(base) if p.extended]
    return {kind: [p for p in pieces if p.part == kind] for kind in felyne_data.KINDS}


def reserve(code: bytes, base: str, layout: Layout) -> bytes:
    """Room for them in the Palico tables, each id a copy of the default piece (as every id no piece owns), after the
    ported monsters' blocks if the run has any. The four functions of the save's marks change with the tables."""
    past = _past(base)
    ends = {kind: max((p.new_id + 1 for p in pieces), default=0) for kind, pieces in past.items()}
    counts = {kind: TABLES["palico", kind].count for kind in past}
    if all(felyne_data.word(code, at) == felyne_data.va(felyne_data.TABLE[kind].offset)
           for kind in felyne_data.STATS_MOVED for at in felyne_data.STATS_POOL[kind]):
        return add_felyne_gear(code, [], layout, {kind: max(0, end - counts[kind]) for kind, end in ends.items()})[0]
    out = bytearray(code)
    for kind, where in felyne_data.locate(code).items():
        if past[kind] and where.count > min(p.new_id for p in past[kind]):
            raise CodeSpaceError(f"Palico {kind} ids {[p.new_id for p in past[kind]]} are taken")
        size = TABLES["palico", kind].record_size
        for piece in range(where.count, ends[kind]):
            at = where.offset + size * piece
            if any(out[at:at + size]):
                raise CodeSpaceError(f"no room for Palico {kind} {piece}")
            out[at:at + size] = hole(out, where.offset, kind, piece).data
    return bytes(out)


def patch_save(code: bytes, base: str, layout: Layout, game_save: bool) -> bytes:
    """Keep the per-kind limits even in builds using default records."""
    ids = {kind: [p.new_id for p in pieces] for kind, pieces in _past(base).items()}
    return patch_felyne_save(code, ids, layout, game_save=game_save)


def keep(code: bytes, base: str, layout: Layout, *, game_save: bool = False) -> bytes:
    """Reserve safe local records after randomization, even without the other game."""
    return patch_save(reserve(code, base, layout), base, layout, game_save)
