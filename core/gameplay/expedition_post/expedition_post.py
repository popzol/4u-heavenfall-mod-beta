"""Expeditions posted as quests (option seamless_coop, Multijugador total, a row of Mod Settings' Gameplay group): the
Everwood's expedition (quests 45000-45002) posted to the Quest Board as a quest
the group can join and play as one quest of the room. expedition_post.c, expedition_post_quest.c and
expedition_post_net.c (the quest's network gates) do it from the sites below; this patcher places the
blocks (the code, the row's number, the variable that holds the poster's record on a joiner's console) and points
the sites at them. The button on the map's expedition window comes from layout.py (the lobby's ui430).

The poster's record of the rank and its rare bit ride in the board post; every console that departs plays them: the
game reads the poster's record in the save's place. The post's tail carries the
poster's progress and random state the small monsters' list reads, so every console builds the same list (B708).
After the quest, a hunter who joined another hunter's post keeps their own record of the rank, its level raised and
never reset (the result's three sites below); the poster's save goes as the game does. An older build's post is
refused with a message of its own (B709), and only the host decides when a later monster comes (B710).

Update's executable; every site's call is checked first. The version maps carry the sites to the base games and MH4G.
"""

from __future__ import annotations

import struct

from core.game.executable import session
from core.game.executable.code_space import (
    BASE_ADDRESS, CodeSpaceError, Layout, bl_target, branch_word, load_layout,
)
from core.game.files import game_layout
from core.game.files.gui.lyt import name_hash
from core.gameplay.expedition_post import layout as panes

BLOCK = "expedition_post"
QUEST_BLOCK = "expedition_post_quest"
DATA = "expedition_post_data"
MARKS = "expedition_post_marks"
STATE = "expedition_post_state"
NO_OPTION = 0xFF                    # expedition_post.c NO_OPTION: the build has no row
FIRST_QUEST = 45000                 # the Everwood's expeditions: 45000 + rank (expedition_post.h EXPEDITION_FIRST)
RANKS = 3
QUEST_IDS = tuple(FIRST_QUEST + rank for rank in range(RANKS))
STORY_COOP_IDS = (1250, 1251)       # Research: Velocidrome, Research: Yian Kut-Ku (co-op postable, B1022)
STORY_SOLO_ID = 1450                # Gore Magala Drama (solo Depart online without disconnecting, B1022)
DATA_SIZE = 4                       # expedition_post.c struct expedition_post_data
MARKS_SIZE = 2732                   # expedition_post.c struct expedition_post_marks
LANGUAGES = ("jpn", "eng", "fre", "spa", "ger", "ita")   # by game control + 0x11, the game's text language
LABEL_CHARS = 24
ASK_CHARS = 48
OLDER_CHARS, HELP_CHARS = panes.OLDER_CHARS, panes.HELP_CHARS

# The calls the blocks take over: site -> (the game function called there, the block's function)
CALLS = {
    0x243344: (0x23A3CC, "expedition_post_send"),     # FUN_00242f48: the board post of a quest with no record
    0x69B518: (0x6AA194, "expedition_start"),         # FUN_0069b504: a quest starts
    0x69B9FC: (0xC1E46C, "expedition_record"),        # FUN_0069b504: Low Rank's record read
    0xA36E04: (0x9AC3A4, "expedition_join_gate"),     # FUN_00a36d34: A on a Quest Board sheet
    0xAA73D0: (0x2B3A88, "expedition_board_message"),     # FUN_00aa6b4c: the board's refusal window's text (B709)
    0xA13D08: (0xA1C340, "expedition_story_quest"),   # FUN_00a13cb0: online story expedition gate (B1022)
    0xA3BF70: (0xA1C340, "expedition_story_quest"),   # FUN_00a3bf24: map help-line pending story check (B1022)
    0x69BA28: (0xC1E46C, "expedition_record"),        # FUN_0069b504: High Rank's record read
    0x69BA54: (0xC1E46C, "expedition_record"),        # FUN_0069b504: G Rank's record read
    0xA61D38: (0xA6C234, "expedition_info_frame"),    # FUN_00a61a0c: the map's expedition window, a frame
    # FUN_006a9788, the small monsters' list as the quest starts (B708): of a posted expedition, the poster's progress
    # and random state the post carried
    0x6A9824: (0xC21FE0, "expedition_small_cleared"),     # Low Rank's ask of quest 501's clear,
    0x6A99B4: (0xC21FE0, "expedition_small_cleared"),     # High Rank's of 701,
    0x6A99D8: (0xC21FE0, "expedition_small_cleared"),     # and of 10501
    0x6A9BFC: (0x2B568C, "expedition_small_roll"),        # an area's draw from the game control's stream 3
}
# The quest's rare-bit reads (the quest scene's, the executable's) and the result's writes of a rank's record
QUEST_CALLS = {
    0x25A77C: (0xC22B5C, "expedition_rare"),          # FUN_0025a698: the first mark of the forest's quest
    0x25A7D4: (0xC22B5C, "expedition_rare"),          # FUN_0025a698: the second
    0x25A834: (0xC22B5C, "expedition_rare"),          # FUN_0025a698: the third
    0x6AB62C: (0xC22B5C, "expedition_result_rare"),   # FUN_006ab4bc: the result's (set: the rank's level reset to 0)
    0x6AB79C: (0x10ED68, "expedition_result_record"),     # FUN_006ab4bc: the new record copied over the save's
    0x6AB7AC: (0xC23400, "expedition_result_rare_bit"),   # FUN_006ab4bc: the new rare bit written to the save
}

# The quest's network gates. FUN_0069b504 sets the quest word's bit 0x40000000 (quest manager + 0xAD64) on every
# expedition, and each of
# these sites reads it beside the room's test (FUN_002b5ac8) as "this quest is played alone": the bit set, the
# console sets the quest up offline, sends nothing, waits for no one, clears the room's answers to an arrival, offers
# no Shoutouts and never withdraws its board post. Their test of the bit goes to expedition_post_net, which hides the
# bit while the quest is a posted expedition set off from the board with a room up. The bit's other readers (the
# expedition's own rules: when arrivals come, gathering, results, the Guild Quests it finds) keep it. A test
# `tst r0, #0x40000000` (or `ands r0, r0, #0x40000000`) becomes a `bl` to a stub that sets the same flags (and r0,
# for `ands`); a call of FUN_0069aef8 (the bit, as 0 or 1) a call of expedition_local.
NET_BLOCK = "expedition_post_net"
TST_R0 = 0xE3100101                 # tst r0, #0x40000000
ANDS_R0 = 0xE2100101                # ands r0, r0, #0x40000000
TST_STUB = "expedition_net_tst"
ANDS_STUB = "expedition_net_ands"
QUEST_IS_EXPEDITION = 0x69AEF8      # FUN_0069aef8(quest manager): the bit, 0 or 1 (GAME_SYMBOLS quest_no_box_rewards)
NET_TESTS = {
    0x69B3BC: TST_R0,       # FUN_0069b384, the quest scene's set-up: FUN_002b50d0 (networked) or FUN_002b4e50 (alone)
    0x69B494: TST_R0,       # FUN_0069b384: the hunters' count (*0xFB83E8 + 0xAA8) left as the room's, or 1
    0x69D024: TST_R0,       # FUN_0069cd98, step 6: wait for every member's answer (message 0x11, 0x1C)
    0x69F49C: TST_R0,       # FUN_0069f2f8: a Supply Box take asked of the host
    0x6A178C: TST_R0,       # FUN_006a162c, the quest messages' handler: its answer 7,
    0x6A1888: TST_R0,       # its answer 0xD,
    0x6A1974: TST_R0,       # and its answer 0xE
    0x6A938C: TST_R0,       # FUN_006a92d0: the hunters' values taken from each member (alone: the console's own)
    0x6A9FA4: TST_R0,       # FUN_006a9f74: message 0x11, 5
    0x6AA034: TST_R0,       # FUN_006a9ff4: message 0x11, 0x11
    0x6AB288: TST_R0,       # FUN_006ab1c8: message 0x11 (0x18 bytes)
    0x6ABAB0: TST_R0,       # FUN_006aba40, the quest failed: its board post withdrawn (FUN_00243954). Its branch for
    #                         the quest over (0x6ABAF4: told to the room, every hunter's quest over) keeps the bit: a
    #                         hunter who ends or completes an expedition leaves alone (B712)
    0x6AC20C: TST_R0,       # FUN_006ac148: message 0x11, 0x14,
    0x6AC27C: TST_R0,       # and the same
    0x6AD650: TST_R0,       # FUN_006ad61c: message 0x11, 6 + n
    0x6AD6E0: TST_R0,       # FUN_006ad6a0: the Supply Box's request and the host's grant (0x11, 1 and 0xC)
    0x6B0528: TST_R0,       # FUN_006b04e4: message 0xF, 1
    0x6B1CA8: ANDS_R0,      # FUN_006b1c48: a skill of any member's (alone: the console's hunter's)
    0x6B286C: TST_R0,       # FUN_006b2830: message 0x11, 0xE
    0x6B5FF4: TST_R0,       # FUN_006b5f44: an objective's notice shown alone,
    0x6B6050: TST_R0,       # or sent to the room (0x11, 0x16)
    0x6B7064: TST_R0,       # FUN_006b7028: message 0x11, 0xD
    0x6BC518: TST_R0,       # FUN_006bc3f0: a change sent (FUN_006a9ff4)
    0x6BC800: TST_R0,       # FUN_006bc764: the same
    0x6BCC1C: TST_R0,       # FUN_006bcb70: story quest give-up branch withdrawing the board post (B1022)
    0x69CDFC: TST_R0,       # FUN_0069cd98, step 1: the members' answers to the arrival cleared (B701)
}
NET_CALLS = (                   # the calls of FUN_0069aef8 there
    0x2467F8,       # FUN_002466f8: a quest message broadcast to the room (dropped for the bit)
    0x244B7C,       # FUN_00244b10: a short quest message broadcast (dropped for the bit)
    0x6832EC,       # FUN_006832c8: a hunter absent: the room's member test (FUN_002b43fc), or none
    0x6890E4,       # FUN_0068907c: the next present hunter, by the same test
    0x6854F4,       # FUN_0068545c: the same test,
    0x685574,       # FUN_0068545c: the same test,
    0x685674,       # FUN_0068545c: and once more
    0x97E0C4,       # FUN_0097e060: a quest notice: the room's (FUN_002b1040), or the console's own box
    0x661AA0,       # FUN_00661a30: a hunter's state's limit, the room's or the console's,
    0x661AE8,       # FUN_00661a30: and its message to the room (FUN_006b7028)
    0x66393C,       # FUN_006638d8: the same message
    0x696C3C,       # FUN_00696bc0: a member's meal skills, its own (game control + 0xD9C) or the console's
    0x65B9FC,       # the quest scene's start: waits for the room (the next step) or goes on alone (step 10)
    0x65BFF4,       # the quest scene's next step: the same
    0x65C624,       # the quest scene's end: the quest's board post withdrawn (FUN_00243954)
    0xB5D1AC,       # FUN_00b670c0, a cart: the reward's cut told to the host, or made at once (FUN_006a1c30)
    0x610788,       # FUN_00610658: the communication menu's Shoutouts in a quest (its kind 4; B702)
)
# A teammate's cart: FUN_006a162c's answer 7 (the host's message to the room that hunter n fainted,
# handled on every console) ends with `b FUN_006a1c30(quest manager, n)`, whose branch for the bit counts every cart as
# the console's own. The branch goes to expedition_cart (expedition_post_net.c): a teammate's cart in a posted
# expedition the room plays shows the game's notice for a teammate; the rest goes to FUN_006a1c30.
CART_SITE, CART_COUNT = 0x6A172C, 0x6A1C30
CART_FUNCTION = "expedition_cart"
# The arrivals: FUN_006bb458's `bl FUN_006ae9bc`, the arrivals' machine of an expedition and of a
# Guild Quest, run by every console on its own clock and rolls. In a posted expedition the room plays, a member that is
# not the host waits for the host's arrival instead of rolling its own (expedition_post_net.c expedition_arrivals).
ARRIVALS_SITE, ARRIVALS = 0x6BB834, 0x6AE9BC
ARRIVALS_FUNCTION = "expedition_arrivals"
# The quest manager's fields expedition_arrivals reads (its words expedition_qm_fields: the machine's step, the next
# arrival's index, the host's records received), where a version keeps them other than the update's: MH4G's from its
# FUN_0068b334 (FUN_006ae9bc: +0xAD1F, and +0xD9E7 in place of +0xE1EF) and FUN_006794fc (FUN_0069cd98's step 5: +0xDE98
# in place of +0xE6A0)
QM_FIELDS = {"jpn_base": (0xAD1F, 0xD9E7, 0xDE98)}


def supports_expedition_post(code: bytes) -> bool:
    """True if every site holds the update's call, and every network gate its test or call (not yet patched)."""
    try:
        return (all(bl_target(code, at) == callee for at, (callee, _) in {**CALLS, **QUEST_CALLS}.items()) and
                all(struct.unpack_from("<I", code, at - BASE_ADDRESS)[0] == word for at, word in NET_TESTS.items()) and
                all(bl_target(code, at) == QUEST_IS_EXPEDITION for at in NET_CALLS) and
                bl_target(code, ARRIVALS_SITE) == ARRIVALS and
                code[CART_SITE - BASE_ADDRESS:CART_SITE - BASE_ADDRESS + 4] == branch_word(CART_SITE, CART_COUNT))
    except struct.error:
        return False


def post_data(option: int | None = None) -> bytes:
    """The block expedition_post_data (expedition_post.c struct expedition_post_data): the row's number (None: none)."""
    return struct.pack("<B3x", NO_OPTION if option is None else option)


def _texts(settings: dict, pick, chars: int) -> bytes:
    """The texts of each language the game can run in (the game's language byte's order), as the current game's files
    take them (MH4G: its chosen language in every slot), each 0-ended unless full."""
    out = b""
    files = game_layout.languages()
    for lang in LANGUAGES:      # a language the game has no files of (MH4U's Japanese): English; MH4G: its own
        text = pick(settings, lang if lang in files else "eng" if "eng" in files else files[0])
        out += text.encode("utf-16-le").ljust(2 * chars, b"\x00")
    return out


def marks_data(layouts: panes.Places | None | bool = None, curated: dict | None = None) -> bytes:
    """The block expedition_post_marks (expedition_post.c struct expedition_post_marks): the name hashes of the window's
    group, the new button's null and text, the game's cursor and the new button's, how far the new button's touch region
    lies from Depart's, whether the run's layouts have the button (`layouts`: the places of Depart's panes, which the
    code writes; None or False: they do not), the hubs, the button's label and the question before the post in each
    language the game can run in, Depart's null and frame hashes with the game's values of the panes the code squeezes
    and the squeezed ones (layout.py `Places`), and last the board's message on an older build's post and the new
    button's help line."""
    settings = panes.load_settings(curated)
    places = layouts if isinstance(layouts, panes.Places) else None
    if layouts is True:
        raise CodeSpaceError("expedition post: the layouts' places are needed, not a flag")
    out = bytearray(struct.pack("<5If4B", name_hash(panes.WINDOW_GROUP), name_hash(panes.POST),
                                name_hash(panes.POST_TEXT), name_hash(panes.CURSOR), name_hash(panes.POST_CURSOR),
                                panes.post_offset(settings), int(places is not None), *settings["hubs"]))
    out += _texts(settings, panes.label, LABEL_CHARS)
    out += _texts(settings, panes.ask, ASK_CHARS)
    out += struct.pack("<2I", name_hash(panes.BUTTON), name_hash(panes.FRAME))
    zero = (0.0,) * len(panes.PLACE_FIELDS)
    out += struct.pack(f"<{2 * len(zero)}f", *(places.own if places else zero), *(places.squeezed if places else zero))
    out += _texts(settings, panes.older, OLDER_CHARS) + _texts(settings, panes.help_line, HELP_CHARS)
    if len(out) != MARKS_SIZE:
        raise CodeSpaceError(f"{MARKS}: {len(out)} bytes, expedition_post.c's struct has {MARKS_SIZE}")
    return bytes(out)


def patch_expedition_post(code: bytes, layout: Layout | None = None, option: int | None = None,
                          layouts: panes.Places | None | bool = None) -> bytes:
    """`code` (the update's executable, extended) with posted expeditions. `option`: the number of Mod Settings' row
    (mod_options.py OPTION_IDS seamless_coop) when the build has it; without it the feature is always on. `layouts`:
    the places of Depart's panes in the run's lobby layouts, which have the buttons (layout.expedition_files,
    layout.expedition_places); the code shows them only then (False or None: no button). Run inside
    session.recording() (the town's blocks are the town's pack's)."""
    if not supports_expedition_post(code):
        raise CodeSpaceError("expedition post: a quest start, board post, record read or network gate is not the "
                             "update's (another executable, or already patched)")
    layout = layout or load_layout()
    out = bytearray(code)
    layout.place(out, BLOCK)
    layout.place(out, QUEST_BLOCK)
    layout.place(out, DATA, post_data(option))
    layout.place(out, MARKS, marks_data(layouts))
    layout.reserve(out, STATE)
    for at, (callee, function) in CALLS.items():
        layout.hook(out, at, layout.symbol(BLOCK, function), calls=callee)
    for at, (callee, function) in QUEST_CALLS.items():
        layout.hook(out, at, layout.symbol(QUEST_BLOCK, function), calls=callee)
    layout.place(out, NET_BLOCK)
    for at, word in NET_TESTS.items():
        stub = TST_STUB if word == TST_R0 else ANDS_STUB
        layout.hook(out, at, layout.symbol(NET_BLOCK, stub), original=struct.pack("<I", word))
    for at in NET_CALLS:
        layout.hook(out, at, layout.symbol(NET_BLOCK, "expedition_local"), calls=QUEST_IS_EXPEDITION)
    layout.hook(out, CART_SITE, layout.symbol(NET_BLOCK, CART_FUNCTION), original=branch_word(CART_SITE, CART_COUNT),
                link=False)
    layout.hook(out, ARRIVALS_SITE, layout.symbol(NET_BLOCK, ARRIVALS_FUNCTION), calls=ARRIVALS)
    fields = layout.symbol(NET_BLOCK, "expedition_qm_fields")
    for index in range(3):
        session.note_version_data(fields + 4 * index, {key: words[index] for key, words in QM_FIELDS.items()})
    return bytes(out)
