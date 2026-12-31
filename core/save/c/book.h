/* Received Guild Cards. Same pictures as a plain peer, in the file builder's buffer only.
 * HFXC v4 stores only changed IDs. A zero is never a substitution. */
#include "book_table.h"
#define BOOK_AT 0x4000
#define BOOK_ROW(i) (BOOK_AT + (i)*17)
_Static_assert(HF_EXTRAS_CARD_ENTRIES_AT + HF_EXTRAS_ENTRY_SIZE*HF_EXTRAS_CARD_CAPACITY <= BOOK_AT &&
               BOOK_ROW(HF_EXTRAS_BOOK_CARDS) <= HF_EXTRAS_CARD_IMAGE_SIZE, "HFXC book storage");

static u32 book_id(u32 type, u32 id, u32 mask)
{
    if (!id || id >= 1024 || type > 23) return 0;
    u32 key = (type << 10) | id, lo = 0, hi = sizeof book_ids / sizeof *book_ids;
    while (lo < hi) {
        u32 mid = (lo + hi) / 2;
        if ((book_ids[mid] & 32767) < key) lo = mid + 1;
        else hi = mid;
    }
    for (; lo < sizeof book_ids / sizeof *book_ids && (book_ids[lo] & 32767) == key; lo++)
        if (book_ids[lo] & mask) return book_ids[lo] >> 19;
    return type >= 21 && id >= BOOK_LIMIT(type) ? BOOK_BASIC : 0;
}

/* With no row, just detect. The greeting is 72 bytes shorter in MH4G. */
static int book_gear(u8 *page, u8 *row, u32 jp, int back)
{
    u32 mask = 1u << (15 + 2*jp + (page[0x17a-72*jp] & 1)), changed = 0;
    for (u32 n = 0; n < 11; n++) {
        u8 *p = page + (n < 6 ? 0x32 + 28*n :
                 (n == 6 ? 0x10c2 : n == 7 ? 0x1107 : n == 8 ? 0x1106 : n == 9 ? 0x1151 : 0x1150) - 72*jp);
        u32 type = n < 6 ? p[-2] : n == 6 ? 21 : 23 - (n & 1);
        u32 id = n < 6 ? rd16(p) : *p;
        if (n < 6 && type > 20) continue;
        u32 put = back ? (n < 6 ? rd16(row+2*n) : row[n+6]) : book_id(type,id,mask);
        if (!put) continue;
        if (!row) return 1;
        if (n < 6) {
            if (!back) wr16(row+2*n,id);
            wr16(p,put);
        } else {
            if (!back) row[n+6] = (u8)id;
            *p = (u8)put;
        }
        changed = 1;
    }
    return changed;
}

int hf_extras_card_has_at(const u8 *card, u32 size, u32 jp)
{
    int result = has(HF_EXTRAS_CARD,card,size);
    if (result) return result;
    for (u32 i = 0; i < HF_EXTRAS_BOOK_CARDS; i++)
        if (book_gear((u8 *)card + 0x18 + 0x1200*i,0,jp,0)) return 1;
    return 0;
}

void hf_extras_book_undo(u8 *card, u8 *image)
{
    if (image[4] == 4)
        for (u32 i = 0; i < HF_EXTRAS_BOOK_CARDS; i++)
            book_gear(card + 0x18 + 0x1200*i,image+BOOK_ROW(i),image[7],1);
}
