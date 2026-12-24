/* The battle music's block: what the hunter
 * chose to hear in fights, in the Layered Sets' files at HFLS_SPARE_AT (layered_sets_file.h struct hfls_image). Its
 * Python twins: core/save/layered_sets_file.py (the places) and core/music/battle/block.py (build and parse).
 *
 * All zero is "never written": nothing assigned, the switch on, a playlist going on from quest to quest. Every field
 * keeps its place for ever; a later version is neither used nor written over. Freestanding: types, constants and the
 * two accessors' prototypes. */

#ifndef HEAVENFALL_BATTLE_BLOCK_H
#define HEAVENFALL_BATTLE_BLOCK_H

#include <stdint.h>

#define HFBM_MAGIC          0x4D424648u     /* "HFBM"; 0 while never written */
#define HFBM_VERSION        1
#define HFBM_SIZE           0x290
#define HFBM_MAPS           64              /* one assignment per map id */
#define HFBM_MONSTERS       256             /* one assignment per monster id */

/* An assignment (u16): HFBM_NOTHING; 1 to HFBM_LAST_TRACK a track id of the Jukebox's catalogue; HFBM_PLAYLIST + n the
 * Jukebox's playlist n (0 to HFBM_PLAYLISTS - 1). A value the build does not know plays as nothing and is kept. */
#define HFBM_NOTHING        0
#define HFBM_LAST_TRACK     0x7FFF
#define HFBM_PLAYLIST       0x8000
#define HFBM_PLAYLISTS      8

/* What a playlist does in fights when the next quest starts (hfbm_block.restart) */
#define HFBM_GO_ON          0               /* it goes on where it was, until the game is closed */
#define HFBM_START_OVER     1               /* it begins again */

struct hfbm_block {
    uint32_t magic;                     /* +0x00 HFBM_MAGIC */
    uint16_t version;                   /* +0x04 HFBM_VERSION */
    uint16_t zero06;
    uint8_t off;                        /* +0x08 0 the assignments play, 1 they do not */
    uint8_t restart;                    /* +0x09 HFBM_GO_ON, HFBM_START_OVER */
    uint16_t every;                     /* +0x0A every fight's assignment */
    uint32_t zero0c;
    uint16_t maps[HFBM_MAPS];           /* +0x10 by the map's id */
    uint16_t monsters[HFBM_MONSTERS];   /* +0x90 by the monster's id */
};

_Static_assert(sizeof(struct hfbm_block) == HFBM_SIZE, "hfbm_block");
_Static_assert(__builtin_offsetof(struct hfbm_block, version) == 0x04, "hfbm_block.version");
_Static_assert(__builtin_offsetof(struct hfbm_block, off) == 0x08, "hfbm_block.off");
_Static_assert(__builtin_offsetof(struct hfbm_block, restart) == 0x09, "hfbm_block.restart");
_Static_assert(__builtin_offsetof(struct hfbm_block, every) == 0x0A, "hfbm_block.every");
_Static_assert(__builtin_offsetof(struct hfbm_block, maps) == 0x10, "hfbm_block.maps");
_Static_assert(__builtin_offsetof(struct hfbm_block, monsters) == 0x90, "hfbm_block.monsters");

/* The accessors, resident ARM code (core/equipment/layered/layered_sets_save.c, block layered_sets_code). */

/* For the fights, in any frame: the loaded hunter's block, or 0 (the game's music) without the save's hooks, before
 * his files were read, while the loaded slot's byte does not name the image's hunter, or for a block of a later
 * version. Never writes anything. A block never written is all zero. */
const struct hfbm_block *battle_block_now(void);

/* For the town's menu: the loaded hunter's block to change in place, its magic and version stamped when it was never
 * written; the game's next save writes it. 0 when nothing would be saved (layered_sets_now) or for a block of a later
 * version: refuse to assign. Not for a load's frames: layered_sets_now empties an image of another hunter. */
struct hfbm_block *battle_block_edit(void);

#endif
