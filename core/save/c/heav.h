/* What an older Heavenfall left in MH4U's own plain userN / cardN: gear and Felyne gear past MH4U's counts, their
marks, the cleared bits and log entries of
 * Heavenfall's quests, the new monster ids' records. The game (Heavenfall Beta) sets them apart into the slot's
 * sidecar hfheavN and cleans the file; hf_heav_join below puts them back. The twin of core/save/heav.py, which emits
 * heav_tables.h.
 *
 * Freestanding as extras.c: no libc, no globals, no data of its own, byte-wise access, no divide; the stack holds
 * about 3 KB (a CRC table, an entry's data, the book cards' CRCs). A file is a whole plain userN (HF_EXTRAS_USER_SIZE)
 * or cardN (HF_EXTRAS_CARD_SIZE), told apart by its size; the sidecar is HF_HEAV_SIZE bytes. Negative results are
 * HF_EXTRAS_E_ARG, _E_SIZE, _E_FULL, and nothing changed.
 *
 * The main edition's programs (its export and Bring) also set apart the Guild Quests the retail game's check refuses
 * (kind HF_HEAV_GUILD; guild_quest_record.c, linked with heav.c, answers for the check). A build compiled with
 * HF_HEAV_NO_MAIN (Heavenfall Beta's game) holds none of that code and links nothing more. */

#ifndef HEAVENFALL_SAVE_HEAV_H
#define HEAVENFALL_SAVE_HEAV_H

#include <stdint.h>

#include "extras.h"
#include "heav_tables.h"

/* Encode old raw MH4U Palico ids for an outgoing hunter, before separating other content. */
void hf_heav_encode_palicos(uint8_t *user);
int hf_heav_raw_palicos(uint8_t *user, int japan, int encode);

/* 1 when the file holds something of the table (hf_heav_clean would change it), else 0. */
int hf_heav_has(const uint8_t *file, uint32_t size);

/* The file as MH4U knows it, in place: a piece past the counts as the first of its type (its index kept), a Felyne
 * piece as Derring, the marks and quest bits past MH4U's cleared, Heavenfall's quests out of the logs, the new ids'
 * records zero, the full mod's combinations not learned and out of the Combo List's own orders, a Guild Quest the
 * game's check refuses out of its list (the list closed up). The places changed. */
int hf_heav_clean(uint8_t *file, uint32_t size);

/* 1 when MH4U knows every byte of the file: nothing of the extras' (fields, whole mark: hf_extras_*_has) and nothing
 * of this table; else 0. A userN's tail is never read. */
int hf_heav_mh4u_clean(const uint8_t *file, uint32_t size);

#ifndef HF_HEAV_NO_MAIN
/* The same without the main edition's rows, for a save Heavenfall Beta's game keeps clean ("Take my save to MH4U" of
 * its launcher): a Guild Quest MH4U refuses does not count, since that game never takes one out. */
int hf_heav_beta_clean(const uint8_t *file, uint32_t size);
#endif

/* What hf_heav_clean would change, appended to the sidecar `heav` of slot `slot` as one block (a sidecar whose header
 * is not valid or names another slot is started anew). HF_HEAV_NOTHING: nothing to set apart; HF_HEAV_ALREADY: the
 * sidecar holds it all (clean without a write); HF_EXTRAS_E_FULL: no room (keep the file whole); in these three the
 * sidecar is not touched. HF_HEAV_APPENDED: the sidecar to write, then clean. The file is never changed. */
int hf_heav_append(const uint8_t *file, uint32_t size, uint8_t *heav, uint32_t heav_size, uint32_t slot);

/* Export (core/save/heav.py without): the sidecar of `slot` with the blocks of every hunter but the `count` 8-byte
 * `identities`, in their order, made again into `out` (HF_HEAV_SIZE bytes, apart from `heav`). 1: `out` holds them;
 * 0: no block is left or the sidecar is not one of `slot`'s (`out` zero). */
int hf_heav_without(const uint8_t *heav, uint32_t heav_size, const uint8_t *identities, uint32_t count, uint32_t slot,
                    uint8_t *out);

/* Bring: the sidecar's content for the file's hunter back into the file (after the extras' join), in place. The
 * pieces that found no room (>= 0); 0 without a valid sidecar. The sidecar is not changed. */
int hf_heav_join(uint8_t *file, uint32_t size, const uint8_t *heav, uint32_t heav_size);
/* `imported`: the Palico pieces came another way. *pieces (may be 0): of the left-overs, those that are no Guild Quests */
int hf_heav_join_after(uint8_t *file, uint32_t size, const uint8_t *heav, uint32_t heav_size, int imported, int *pieces);

/* The sidecar's valid blocks (0 when its header is not valid). */
int hf_heav_blocks(const uint8_t *heav, uint32_t heav_size);

#ifndef HF_HEAV_NO_MAIN
/* The Guild Quests that find no room at a Bring: what
 * hf_heav_join left without a place, and what waits already in the own extdata's file of the same format, as a list of
 * entries (the sidecar's), each with its record at + HF_HEAV_ENTRY_SIZE + 4. Its second byte says where it is: */
#define HF_HEAV_APART  1u           /* the export's sidecar holds it */
#define HF_HEAV_PLACED 2u           /* it has a place now */

/* The CRC32 `value` (0 to start) gone on with a file a Take writes (0: a missing one, nothing); the mark of the
 * source is the last value with its bit 0 set (heav.py source_mark). */
uint32_t hf_heav_source(uint32_t value, const uint8_t *part, uint32_t size);
/* The list for the lists of a file of `kind` (HF_EXTRAS_USER, _CARD, HF_HEAV_SHARED) into `out` (2 * HF_HEAV_SIZE
 * bytes): `file` as hf_heav_join left it (0: there is no such file), `heav` the export's sidecar and `wait` the own
 * waiting file (whole files or 0), `identity` the hunter's (zeros: the shared file's). Its bytes, or HF_EXTRAS_E_ARG. */
int hf_heav_pending(const uint8_t *file, uint32_t kind, const uint8_t *heav, const uint8_t *wait, const uint8_t *identity,
                    uint32_t source, uint8_t *out, uint32_t out_size);
/* The entry at *at (0 to start) and *at past it; 0 at the end. `field` (may be 0) gets its field. */
uint8_t *hf_heav_pending_next(uint8_t *list, uint32_t size, uint32_t *at, uint32_t *field);
/* Each quest in the first empty slot of its list in `file`; those that have a place marked. */
void hf_heav_put_pending(uint8_t *file, uint8_t *list, uint32_t size);
/* The new waiting file of `slot` begun in `out`: other hunters' blocks of `old` (0: none), 1 when there are any. Then,
 * for each file, the list's quests with no place, counted in *waits, and those only the old file held: 1 a block
 * added, 0 nothing to add, HF_EXTRAS_E_FULL no room. */
int hf_heav_wait_begin(const uint8_t *old, uint32_t slot, const uint8_t *identity, uint8_t *out);
int hf_heav_wait_add(uint8_t *out, uint32_t kind, const uint8_t *identity, uint8_t *list, uint32_t size, uint32_t source,
                     uint32_t *waits);
#endif

int hf_heav_tester(uint8_t *user, const uint8_t *before, const uint8_t *heav, uint32_t slot, uint32_t played);

#endif /* HEAVENFALL_SAVE_HEAV_H */
