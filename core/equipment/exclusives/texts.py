"""Use the native description indices of vacant ids, including those outside the Japanese version map."""

import struct
from collections.abc import Callable, Mapping

from core.equipment.exclusives.kinsects import put_name
from core.equipment.exclusives.other_game import LAYOUTS, OTHER, OtherGame, messages
from core.equipment.exclusives.pieces import Piece, check_places, pieces_for
from core.equipment.new_gear.new_texts import LISTS, name_fits, name_kind
from core.game.executable.canonical import BASE
from core.game.files import game_layout
from core.game.files.text.common_texts import CommonTexts

DESCRIPTION_ARRAYS = 0xDF4FE4  # FUN_005a8630 and FUN_005a9264, indexed by equipment type minus one
Translations = Mapping[str, Mapping[str, tuple[str, str]]]


def description_id(game: OtherGame, p: Piece, number: int) -> int:
    """Hunter descriptions have a u16 message number per id. Items and Palico gear use their id directly."""
    if not LISTS[p.list_key].by_array:
        return number
    player = game.player
    at = player.version.to_version(DESCRIPTION_ARRAYS) - BASE + 4 * (p.equipment_type - 1)
    pointer = struct.unpack_from("<I", player.original, at)[0]
    return struct.unpack_from("<H", player.original, pointer - BASE + 2 * number)[0]


def home_texts(other: OtherGame, lang: str) -> dict[str, tuple[str, str]]:
    """One language of the player's second game, keyed like the translation table."""
    names = other.names(lang)
    descriptions = messages(other.common(lang), lang, descriptions=True)
    return {p.key: (names[p.list_key][p.source], descriptions[p.list_key].message(description_id(other, p, p.source)))
            for p in pieces_for(OTHER[other.kind], extended=True)}


def common_texts(base: OtherGame, other: OtherGame | None, translations: Translations, *,
                 extended: bool = True, items_only: bool = False) -> CommonTexts:
    """Inside the run's game_layout. Keep the existing MH4G suit messages. Never silently omit a translation."""
    layout = game_layout.current()
    if layout.name != base.kind or (other and OTHER[base.kind] != other.kind):
        raise ValueError("the text layout must match the base game")
    languages = [layout.text_key(lang) for lang in layout.languages]
    native = {}
    if other:
        native = {lang: home_texts(other, lang) for lang in languages if lang in LAYOUTS[other.kind].languages}
    else:
        check_places(pieces_for(base.kind), base.names(layout.languages[0]))
    edits = CommonTexts()
    for p in pieces_for(base.kind, extended=extended):
        if p.suit or (items_only and p.group != "item"):
            continue
        texts = {}
        for lang in languages:
            try:
                texts[lang] = native[lang][p.key] if lang in native else translations[p.key][lang]
            except KeyError as exc:
                raise ValueError(f"{p.key}: missing {lang} text") from exc
        # CommonTexts requires a fallback even for the Japanese-only layout.
        texts.setdefault("eng", texts[languages[0]])
        info = LISTS[p.list_key]
        edits.put(info.name_stem, p.new_id, {lang: pair[0] for lang, pair in texts.items()})
        edits.put(info.exp_stem, description_id(base, p, p.new_id), {lang: pair[1] for lang, pair in texts.items()})
    if other:
        put_name(edits, base.kind, other, languages)
    return edits


def correct_native(edits: CommonTexts, base: OtherGame, translations: Translations,
                   read: Callable[[str], bytes]) -> None:
    """MH4G in English: a piece of its own that the translation names wrongly (another piece's name, a slip) takes our
    name and description, as on MH4U. Where ours only shortens a name past NAME_LIMITS, the long one stays."""
    layout = game_layout.current()
    if base.kind != "mh4g" or layout.text_key("jpn") != "eng":
        return
    names = messages(read(layout.lang_arc("jpn", "core_common.arc")), "jpn")
    for p in pieces_for(OTHER[base.kind], extended=True):
        ours = translations.get(p.key, {}).get("eng")
        if ours is None:
            continue
        info = LISTS[p.list_key]
        for number in p.home_ids:
            shown = names[p.list_key].message(number)
            if shown != ours[0] and name_fits(name_kind(p.list_key), "eng", shown):
                edits.put(info.name_stem, number, {"eng": ours[0]})
                edits.put(info.exp_stem, description_id(base, p, number), {"eng": ours[1]})


def write_texts(base: OtherGame, other: OtherGame, translations: Translations, read: Callable[[str], bytes],
                *, extended: bool = True) -> dict[str, bytes]:
    """Apply to the current copies of core_common.arc, returning RomFS paths and their new bytes."""
    edits = common_texts(base, other, translations, extended=extended)
    correct_native(edits, base, translations, read)
    return edits.files(read)
