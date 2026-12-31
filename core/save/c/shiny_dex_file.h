/* The Shiny Dex's file: a pair per hunter slot, hfdexNa / hfdexNb (N = 1-3),
 * HFDX_FILE_SIZE bytes each, in the extdata the full mod's game plays on. The game reads the pair at a card load and
 * writes one of the two at a card save whose Dex changed (core/gameplay/shiny/shiny_dex_file.c); the 3DS launcher
 * carries a hunter's pair by its header (core/install/launcher/c/bring.c). The PC program's twin is
 * core/save/shiny_dex_file.py, compared with this by tests/save/test_shiny_dex_file.py.
 *
 * Little endian, every field at a fixed place; a later build adds fields only in the spare room and keeps the version.
 * The identity and the slot are where the Layered Sets' header has them.
 *
 *   +0x00 u32 magic | +0x04 u16 version | +0x06 u16 header size | +0x08 u32 generation, the newer of the pair is the
 *   higher | +0x0C u32 CRC32 of [HFDX_HEADER_SIZE, HFDX_FILE_SIZE) | +0x10 the hunter's identity, 8 bytes | +0x18 u8 the
 *   slot, 1-3 | +0x19 u8 zero | +0x1A u16 the counts, HFDX_MONSTERS | +0x1C u16 a count's size, 2 | +0x1E u16 where they
 *   start | +0x20 zero | +0x40 a u16 per monster id: the shinies hunted of that Dex line | +0x240 u16 the chain's Dex line,
 *   0 none | +0x242 u16 its hunts in a row | +0x244 spare, zero. The chain is of the later file, never merged; a file
 *   from before it has zeros there: no chain
 *
 * Header-only, freestanding: static functions over bytes (no struct read off a word: a real 3DS faults on some). */

#ifndef HEAVENFALL_SHINY_DEX_FILE_H
#define HEAVENFALL_SHINY_DEX_FILE_H

#include <stdint.h>

#include "layered_sets_core.h"      /* the byte readers, the writer and the CRC32 */

#define HFDX_MAGIC         0x58444648u      /* "HFDX" */
#define HFDX_VERSION       1
#define HFDX_FILE_SIZE     0x800
#define HFDX_HEADER_SIZE   0x40
#define HFDX_IDENTITY_SIZE 8
#define HFDX_MONSTERS      256              /* a monster's id is a byte */
#define HFDX_COUNT_SIZE    2
#define HFDX_COUNT_MAX     9999u            /* the highest count, as the game's own hunts */
#define HFDX_VERSION_AT    0x04
#define HFDX_HEADER_AT     0x06
#define HFDX_GENERATION_AT 0x08
#define HFDX_CRC_AT        0x0C
#define HFDX_IDENTITY_AT   0x10
#define HFDX_SLOT_AT       0x18
#define HFDX_ENTRIES_AT    0x1A
#define HFDX_STRIDE_AT     0x1C
#define HFDX_PLACE_AT      0x1E
#define HFDX_COUNTS_AT     0x40
#define HFDX_SPARE_AT      0x240            /* what version 1's first files keep at zero, */
#define HFDX_CHAIN_AT      0x240            /* where the chain is since: its line, */
#define HFDX_CHAIN_COUNT_AT 0x242           /* ... and its hunts */

_Static_assert(HFDX_COUNTS_AT == HFDX_HEADER_SIZE, "the counts follow the header");
_Static_assert(HFDX_COUNTS_AT + HFDX_MONSTERS * HFDX_COUNT_SIZE == HFDX_SPARE_AT, "the counts' end");

static inline void hfdx_wr16(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

/* 1 when the header's fixed fields are the format's (shiny_dex_file.py header) */
static inline int hfdx_header_ok(const uint8_t *h)
{
    return h != 0 && hfls_rd32(h) == HFDX_MAGIC && hfls_rd16(h + HFDX_VERSION_AT) == HFDX_VERSION &&
           hfls_rd16(h + HFDX_HEADER_AT) == HFDX_HEADER_SIZE && hfls_rd16(h + HFDX_ENTRIES_AT) == HFDX_MONSTERS &&
           hfls_rd16(h + HFDX_STRIDE_AT) == HFDX_COUNT_SIZE && hfls_rd16(h + HFDX_PLACE_AT) == HFDX_COUNTS_AT;
}

/* 1 when the file is a Dex of a later version than this build knows: never written over (shiny_dex_file.py later) */
static inline int hfdx_later(const uint8_t *h)
{
    return h != 0 && hfls_rd32(h) == HFDX_MAGIC && hfls_rd16(h + HFDX_VERSION_AT) > HFDX_VERSION;
}

/* 1 when the header is the format's and names the hunter `identity` (HFDX_IDENTITY_SIZE bytes) in `slot` (1-3); the
 * CRC is not looked at (shiny_dex_file.py owned_by) */
static inline int hfdx_owned(const uint8_t *h, const uint8_t *identity, uint32_t slot)
{
    uint32_t i;
    if (!hfdx_header_ok(h) || h[HFDX_SLOT_AT] != slot)
        return 0;
    for (i = 0; i < HFDX_IDENTITY_SIZE; i++)
        if (h[HFDX_IDENTITY_AT + i] != identity[i])
            return 0;
    return 1;
}

/* CRC32 of a whole file's bytes past the header */
static inline uint32_t hfdx_body_crc(const uint8_t *file)
{
    return hfls_crc32(0, file + HFDX_HEADER_SIZE, HFDX_FILE_SIZE - HFDX_HEADER_SIZE);
}

/* 1 when a whole file (HFDX_FILE_SIZE bytes) is the format's and its CRC holds: a torn file fails */
static inline int hfdx_valid(const uint8_t *file)
{
    return hfdx_header_ok(file) && hfls_rd32(file + HFDX_CRC_AT) == hfdx_body_crc(file);
}

/* The header of a whole file whose body is in place, sealed with the body's CRC; the reserved bytes stay */
static inline void hfdx_seal(uint8_t *file, const uint8_t *identity, uint32_t slot, uint32_t generation)
{
    uint32_t i;
    hfls_wr32(file, HFDX_MAGIC);
    hfdx_wr16(file + HFDX_VERSION_AT, HFDX_VERSION);
    hfdx_wr16(file + HFDX_HEADER_AT, HFDX_HEADER_SIZE);
    hfls_wr32(file + HFDX_GENERATION_AT, generation);
    for (i = 0; i < HFDX_IDENTITY_SIZE; i++)
        file[HFDX_IDENTITY_AT + i] = identity[i];
    hfdx_wr16(file + HFDX_SLOT_AT, slot);
    hfdx_wr16(file + HFDX_ENTRIES_AT, HFDX_MONSTERS);
    hfdx_wr16(file + HFDX_STRIDE_AT, HFDX_COUNT_SIZE);
    hfdx_wr16(file + HFDX_PLACE_AT, HFDX_COUNTS_AT);
    hfls_wr32(file + HFDX_CRC_AT, hfdx_body_crc(file));
}

#endif
