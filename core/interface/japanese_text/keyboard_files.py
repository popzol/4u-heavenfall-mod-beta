"""The files of MH4U's keyboard: its messages, its full keys' row and its kana page, and the Japanese conversion
dictionary."""

import struct
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from core.game.executable.romfs import RomFS
from core.game.files.arc import ArcEntry, parse_arc, write_arc
from core.game.files.gui.lanl import ANIMATION, LANL_TYPE_HASH, TARGET, TRACK, Animations, Property
from core.game.files.gui.lyt import LYT_TYPE_HASH, Layout, name_hash, parse_lyt
from core.game.files.text import skmt
from core.interface.japanese_text import kana, keyboard

ARCHIVE = "system/swkbd/archive{region}/{name}.arc"
CONVERTER = {"system/swkbd/" + name: Path(__file__).with_name(name) for name in ("kanji.bin", "SudachiDict.txt")}
COMMON, FULL, QWERTY = (ARCHIVE.replace("{name}", name) for name in ("Common", "Full", "Qwerty"))
JAPANESE = r"system\swkbd\message\swkbd_JP_Japanese"
STYLES_TYPE_HASH = 0x19278D07       # the messages' styles: 40 bytes each, its hash at + 4, its width's scale at + 24
STYLE_ROW, STYLE_SCALE = struct.Struct("<6I4f"), 24

SPACE = "\u2423"                    # ␣: a character of the mod's page of the font (font.py), the phone keys' picture
LETTERS_KEY, TAB = "ABC", "Kana"
OWN_TEXTS = {"qwerty_eiji": LETTERS_KEY, "kana50_space": SPACE, "cell_space": SPACE}
# The names of the tabs that four in a row leave no room for, and the scale of their letters' width (the game's is
# 0.6; it draws at the whole number under 25 times it)
NARROW = {"Symboles": 0.56, "Téléphone": 0.52}
LANGUAGES = dict(en="English", fr="Français", de="Deutsch", es="Español", it="Italiano", nl="Nederlands",
                 pt="Português", ru="Русский", ja="日本語")
RUSSIAN = "ChangeDictionaryEU_T_BtnB_07"

# Romaji as each country types: the order of MH4G's keys on a French and on a German keyboard, told by the letters the
# usual one has. The capitals and the keys with shift move with them.
ROMAJI = "1234567890ーqwertyuiopasdfghjkl:「」zxcvbnm、。/=@"
ORDERS = {"azerty": "1234567890ーazertyuiopqsdfghjklm「」wxcvbn、。:/=@",
          "qwertz": "1234567890ーqwertzuiopasdfghjkl:「」yxcvbnm、。/=@"}
ROMAJI_KEYS = ("qwerty_keytop_jp", "qwerty_keytop_jp_c", "qwerty_keytop_jp_s")

# The full keys' last row. The language's key goes between the space key and the three script keys, which stay in
# their places: 40 of the 100 pixels the space key's picture has, over its end (keyboard.c cuts where it is touched).
# Its picture is the shift key's, whose corners are square. Positions grow to the left; name -> (x, width).
WINDOW_TEXTURE = 0x74               # a window's record: its texture's index
LANGUAGE_KEY = {"N_Key_dictionary": (-34.0, None), "P_dictionary": (0.0, 40.0), "P_dictionaryIcon": (11.0, None),
                "T_dictionary": (-10.0, 22.0), "B_dictionary": (-34.0, 40.0)}
LANGUAGE_PICTURES = {"KtpDictionary_GSM_MQ_NOMIP": "KtpQweKeySft_GSM_MQ_NOMIP",
                     "KtpDictionaryon_GSM_MQ_NOMIP": "KtpQweKeySfton_GSM_MQ_NOMIP"}
TEXTURE = 26                        # the animations' property of a window's texture
# The kana page's delete key, with the arrow of the other pages: its picture, place, size and part of the texture
DELETE_ICON, DELETE_PICTURE = "Keytop_50on_P_key_Bspicon", r"system\swkbd\tga_out\KtpQweBsp_AM_NOMIP"
DELETE_X, DELETE_SIZE, DELETE_PART = 1.0, (22.0, 16.0), (0.0, 0.0, 1.25, 2.0)
WINDOW_PART = 0x28


def _japanese(archive: bytes) -> dict[str, skmt.Message]:
    """The messages the mod adds to MH4U's, from MH4G's keyboard archive."""
    source = skmt.parse_skmt(next(e.data for e in parse_arc(archive).entries
                                  if e.name == JAPANESE and e.type_hash == skmt.SKMT_TYPE_HASH))
    added = {name: source[theirs] for name, theirs in keyboard.MESSAGES.items()}
    if added[ROMAJI_KEYS[0]].text != ROMAJI:
        raise ValueError("MH4G's keys for romaji are not the expected ones")
    return added | {name: replace(added[name], text=text) for name, text in OWN_TEXTS.items()}


def letters_shown(archive: bytes) -> str:
    """Every letter of the Japanese keyboard's keys. `archive`: MH4G's keyboard archive."""
    chars = {c for message in _japanese(archive).values() for c in message.text if c > " "}
    return "".join(sorted(chars | set(LANGUAGES["ja"])))


def _texts(own: dict[str, skmt.Message], added: dict[str, skmt.Message], *, menu=False) -> dict[str, skmt.Message]:
    """One language's messages: its own, the Japanese keyboard's in its order of letters, and the new labels."""
    texts = own | added
    for name, source in keyboard.SWAPPED.items():
        if name.startswith("cell_"):
            # The Japanese layout has one extra punctuation key. Keep every local key in its own order.
            local = own[source].text.split("\n")
            japanese = added[name].text.split("\n")
            local[-1] = japanese[-1]
            if name.startswith("cell_input_"):
                local[-1] += "".join(c for c in japanese[0] if c not in local[0])
            texts[name] = replace(added[name], text="\n".join(local))
    for letters, order in ORDERS.items():
        if letters in own["qwerty_keytop"].text:
            for name in ROMAJI_KEYS:
                keys = added[name]
                texts[name] = replace(keys, text="".join(keys.text[ROMAJI.index(key)] for key in order))
    for name in own:                                # the narrow key has the phone keys' short names: EN, FR...
        if not menu and name.startswith("qwerty_dic_"):
            texts[name] = replace(own[name], text=own[name.replace("qwerty_", "cell_")].text)
    if menu:
        texts["qwerty_dic_ja"] = replace(own["qwerty_dic_en"], text="JP")
    for language, text in LANGUAGES.items():
        style = name_hash(RUSSIAN) if language == "ru" else own["dlg_dic_en"].style
        texts["dlg_dic_" + language] = skmt.Message(text, style)
    texts[keyboard.TAB_MESSAGE] = replace(own[keyboard.TAB_MESSAGE], text=TAB)
    return texts


def _narrowed(styles: bytes, texts: dict[str, skmt.Message]) -> bytes:
    """The language's styles with the letters of its long tabs narrower."""
    out = bytearray(styles)
    count, start = struct.unpack_from("<2I", styles, 8)
    for message in texts.values():
        if message.text in NARROW:
            at = next(at for at in range(start, start + count * STYLE_ROW.size, STYLE_ROW.size)
                      if STYLE_ROW.unpack_from(styles, at)[1] == message.style)
            struct.pack_into("<f", out, at + STYLE_SCALE, NARROW[message.text])
    # Cyrillic ink is 6–8 pixels across in a 14-pixel cell. Give both layers of this one button their own
    # spacing. The normal language style is shared by all buttons, including 日本語 replacing Русский.
    end = start + count * STYLE_ROW.size
    row = None
    for at in range(start, end, STYLE_ROW.size):
        offset, style = struct.unpack_from("<2I", styles, at)
        struct.pack_into("<I", out, at, offset + STYLE_ROW.size)
        if style == texts["dlg_dic_en"].style:
            row = bytearray(styles[at:at + STYLE_ROW.size])
    if row is None:
        raise ValueError("the language menu has no button style")
    struct.pack_into("<2I", row, 0, len(out) + STYLE_ROW.size, name_hash(RUSSIAN))
    struct.pack_into("<f", row, 32, -6.0)
    struct.pack_into("<I", out, 8, count + 1)
    out[end:end] = row
    name = RUSSIAN.encode("ascii") + b"\0"
    return bytes(out) + name + bytes(-len(name) % 4)


def _messages(raw: bytes, added: dict[str, skmt.Message], *, menu=False) -> bytes:
    arc = parse_arc(raw)
    styles = {e.name: e for e in arc.entries if e.type_hash == STYLES_TYPE_HASH}
    languages = [e for e in arc.entries if e.type_hash == skmt.SKMT_TYPE_HASH and not e.name.endswith("_Russian")]
    if not languages:
        raise ValueError("the MH4U keyboard archive has no messages")
    for entry in languages:
        texts = _texts(skmt.parse_skmt(entry.data), added, menu=menu)
        entry.data = skmt.build_skmt(texts)
        styles[entry.name].data = _narrowed(styles[entry.name].data, texts)
    return write_arc(arc)


def _page(entries: list[ArcEntry], name: str) -> tuple[ArcEntry, Layout, ArcEntry, Animations]:
    """A page's layout and its animations, each with its entry."""
    found = {e.type_hash: e for e in entries if e.name == rf"system\swkbd\layout_out\{name}"}
    layout, animations = found[LYT_TYPE_HASH], found[LANL_TYPE_HASH]
    return layout, parse_lyt(layout.data), animations, Animations(animations.data)


def _place(layout: Layout, animations: Animations, name: str, x: float, width: float | None) -> None:
    """A pane at `x` with `width`, and its press animation, which holds its place, moved as much."""
    pane = layout.find(name)
    for track in animations.tracks:
        if track.pane_hash == name_hash(name) and track.prop == Property.X:
            track.transform(1.0, x - pane.position[0])
    pane.position = x, pane.position[1]
    if width is not None:
        pane.size = width, pane.size[1]


def _full_keys(raw: bytes) -> bytes:
    arc = parse_arc(raw)
    entry, layout, moving, animations = _page(arc.entries, "Keytop_qwerty")
    for name, (x, width) in LANGUAGE_KEY.items():
        _place(layout, animations, f"Keytop_qwerty_{name}", x, width)
    pictures = [name.split("\\")[-1] for name in layout.textures]
    other = {pictures.index(old): pictures.index(new) for old, new in LANGUAGE_PICTURES.items()}
    key = "Keytop_qwerty_P_dictionary"
    places = [(layout.data, layout.find(key).offset + WINDOW_TEXTURE)]
    places += [(animations.data, track.keys_offset + 0x10 * k + 4) for track in animations.tracks
               if track.pane_hash == name_hash(key) and track.prop == TEXTURE for k in range(track.key_count)]
    for data, at in places:
        struct.pack_into("<I", data, at, other[struct.unpack_from("<I", data, at)[0]])
    entry.data, moving.data = layout.to_bytes(), bytes(animations.data)
    return write_arc(arc)


def _menu_keys(raw: bytes) -> bytes:
    """Keep the original row. The book has two possible positions now, so leave its x to the layout and
    keyboard.c. The press still moves it vertically and changes its picture."""
    arc = parse_arc(raw)
    _, _, moving, animations = _page(arc.entries, "Keytop_qwerty")
    data = animations.data
    icon = name_hash("Keytop_qwerty_P_dictionaryIcon")
    for track in animations.tracks:
        if track.pane_hash != icon or track.prop != Property.X:
            continue
        at, = struct.unpack_from("<I", data, 12 + 4 * track.animation)
        tracks, _, targets, _, count, *_ = ANIMATION.unpack_from(data, at)
        for offset in range(targets, targets + count * TARGET.size, TARGET.size):
            _, pane, first, last = TARGET.unpack_from(data, offset)
            if pane == icon:
                if tracks + first * TRACK.size != track.offset or first == last:
                    raise ValueError("unexpected animation of the keyboard's language key")
                struct.pack_into("<H", data, offset + 8, first + 1)
    moving.data = bytes(data)
    return write_arc(arc)


def _kana_page(raw: bytes) -> bytes:
    arc = parse_arc(raw)
    entry, layout, moving, animations = _page(arc.entries, "Keytop_50on")
    picture = layout.add_texture(DELETE_PICTURE)
    _place(layout, animations, DELETE_ICON, DELETE_X, DELETE_SIZE[0])
    icon = layout.find(DELETE_ICON)
    icon.size = DELETE_SIZE
    struct.pack_into("<4f", layout.data, icon.offset + WINDOW_PART, *DELETE_PART)
    struct.pack_into("<I", layout.data, icon.offset + WINDOW_TEXTURE, picture)
    entry.data, moving.data = layout.to_bytes(), bytes(animations.data)
    return write_arc(arc)


def dictionary_sources(*, xx: bool) -> dict[str, str]:
    """Installed path to donor path. XX has two full Japanese vocabulary tables compatible with MH4U's rg slots."""
    names = {"32/dictionary_rg0_jp.a": "32/dictionary_festa0_jp.a",
             "32/dictionary_rg1_jp.a": "32/dictionary_rabbit0_jp.a"} if xx else {}
    return {f"{keyboard.DICTIONARY}/{name}": f"{keyboard.DICTIONARY_SOURCE}/{names.get(name, name)}"
            for name in keyboard.DICTIONARY_FILES}


def keyboard_files(read: Callable[[str], bytes], other: RomFS | None, xx: RomFS | None = None) -> dict[str, bytes]:
    """MH4U only. Read the archives after Single Screen Mode. Return everything together or fail before writing:
    a missing dictionary file is fatal when the player turns the Japanese keyboard on, even on EUR."""
    added = _japanese(other.read_base(COMMON.format(region=""))) if other else kana.messages(ROMAJI)
    files = {}
    for region in ("_eu", "_us"):
        try:
            common = read(COMMON.format(region=region))
        except (FileNotFoundError, KeyError):
            continue
        files[COMMON.format(region=region)] = _messages(common, added, menu=other is None)
        for path, edit in ((FULL, _kana_page), (QWERTY, _full_keys if other else _menu_keys)):
            files[path.format(region=region)] = edit(read(path.format(region=region)))
    if not files:
        raise ValueError("no EUR or USA keyboard archive in MH4U")
    donor = other or xx
    if donor:
        for target, path in dictionary_sources(xx=not other).items():
            data = donor.read_base(path)
            if not data:
                raise ValueError(f"empty keyboard dictionary file: {path}")
            files[target] = data
    return files


def archives(region: str) -> tuple[str, ...]:
    """The keyboard's archives the mod writes in a game ("_eu" or "_us")."""
    return tuple(path.format(region=region) for path in (COMMON, FULL, QWERTY))
