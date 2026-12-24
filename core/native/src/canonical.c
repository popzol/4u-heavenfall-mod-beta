/* A version's executable laid out as the canonical one: the twin of core/game/executable/canonical.py,
   _to_canonical, step by step (the runs copied, the branch slots re-encoded, the pointer slots translated, the holes
   filled with the trap word). Addresses are Python ints, here int64: the caller refuses values that do not fit.
   Refused: anything the Python twin would raise on (a slot that is no branch, an address with no canonical
   counterpart, a branch out of reach) or do otherwise than plainly (a read or write outside the buffers, a hole that
   is no whole number of words). */

#include "heavenfall_native.h"

typedef struct {
    const int64_t *starts, *ends, *deltas;      /* the runs by version address: start + delta, end + delta, delta */
    int64_t count;
} version_runs;

/* VersionMap.to_canonical: the last run whose version start is at most `address` (bisect_right - 1). */
static int to_canonical(const version_runs *runs, int64_t address, int64_t *out) {
    int64_t lo = 0, hi = runs->count;
    while (lo < hi) {
        int64_t mid = lo + (hi - lo) / 2;
        if (address < runs->starts[mid]) hi = mid; else lo = mid + 1;
    }
    int64_t i = lo - 1;
    if (i < 0 || !(address < runs->ends[i])) return 0;
    *out = address - runs->deltas[i];
    return 1;
}

/* canonical.arm_branch_target */
static int arm_branch_target(int64_t word, int64_t at, int64_t *target) {
    if ((word >> 25 & 7) != 5) return 0;
    int64_t offset = word & 0xFFFFFF;
    offset -= (offset & 0x800000) << 1;
    *target = at + 8 + offset * 4;
    if (word >> 28 == 0xF) *target += (word >> 24 & 1) * 2;
    return 1;
}

/* canonical.arm_branch; a negative delta's bits are its two's complement, as Python's & and >> give them */
static int arm_branch(int64_t word, int64_t at, int64_t target, int64_t *encoded) {
    int64_t delta = target - at - 8;
    if (!(-((int64_t)1 << 25) <= delta && delta < ((int64_t)1 << 25))) return 0;
    uint64_t bits = (uint64_t)delta;
    if (word >> 28 == 0xF) {
        *encoded = 0xFA000000 | (int64_t)(bits >> 1 & 1) << 24 | (int64_t)(bits >> 2 & 0xFFFFFF);
        return 1;
    }
    if (bits & 3) return 0;
    *encoded = (word & 0xFF000000) | (int64_t)(bits >> 2 & 0xFFFFFF);
    return 1;
}

/* canonical.thumb_branch_target */
static int thumb_branch_target(int64_t first, int64_t second, int64_t at, int64_t *target) {
    if ((first & 0xF800) != 0xF000 || (second & 0xE800) != 0xE800) return 0;
    int64_t offset = (first & 0x7FF) << 12 | (second & 0x7FF) << 1;
    offset -= (offset & 0x400000) << 1;
    if ((second & 0xF800) == 0xF800) *target = at + 4 + offset;
    else *target = ((at + 4) & ~(int64_t)3) + offset;
    return 1;
}

/* canonical.thumb_branch */
static int thumb_branch(int64_t first, int64_t second, int64_t at, int64_t target, int64_t *high, int64_t *low) {
    (void)first;
    int blx = (second & 0xF800) == 0xE800;
    int64_t delta = target - (blx ? ((at + 4) & ~(int64_t)3) : at + 4);
    uint64_t bits = (uint64_t)delta;
    if (!(-((int64_t)1 << 22) <= delta && delta < ((int64_t)1 << 22)) || (bits & 1) || (blx && (bits & 2))) return 0;
    *high = 0xF000 | (int64_t)(bits >> 12 & 0x7FF);
    *low = (second & 0xF800) | (int64_t)(bits >> 1 & 0x7FF);
    return 1;
}

HF_EXPORT int hf_to_canonical(const uint8_t *code, int64_t size, uint8_t *out, int64_t base, uint32_t trap,
                              const int64_t *run_starts, const int64_t *run_ends, const int64_t *run_deltas,
                              int64_t run_count, const int64_t *version_starts, const int64_t *version_ends,
                              const int64_t *version_deltas, const int64_t *branch_slots, int64_t branch_count,
                              const int64_t *pointer_slots, int64_t pointer_count, const int64_t *hole_starts,
                              const int64_t *hole_stops, int64_t hole_count) {
    version_runs runs = {version_starts, version_ends, version_deltas, run_count};
    int64_t end = base + size;
    for (int64_t r = 0; r < run_count; r++) {
        int64_t delta = run_deltas[r];
        int64_t start = run_starts[r], stop = run_ends[r];
        if (start < base) start = base;
        if (start < base - delta) start = base - delta;
        if (stop > end) stop = end;
        if (stop > end - delta) stop = end - delta;
        for (int64_t a = start; a < stop; a++) out[a - base] = code[a + delta - base];
    }
    for (int64_t s = 0; s < branch_count; s++) {
        int64_t slot = branch_slots[s], here, target, canonical_target;
        if (slot & 1) {
            int64_t at = slot - 1, high, low;
            if (!hf_inside(size, at - base, 4)) return HF_REFUSED;
            int64_t first = hf_le16(code + at - base), second = hf_le16(code + at - base + 2);
            if (!thumb_branch_target(first, second, at, &target) || !to_canonical(&runs, at, &here)
                || !to_canonical(&runs, target, &canonical_target)
                || !thumb_branch(first, second, here, canonical_target, &high, &low)
                || !hf_inside(size, here - base, 4)) return HF_REFUSED;
            hf_put16(out + here - base, (uint32_t)high);
            hf_put16(out + here - base + 2, (uint32_t)low);
        } else {
            int64_t encoded;
            if (!hf_inside(size, slot - base, 4)) return HF_REFUSED;
            int64_t word = hf_le32(code + slot - base);
            if (!arm_branch_target(word, slot, &target) || !to_canonical(&runs, slot, &here)
                || !to_canonical(&runs, target, &canonical_target)
                || !arm_branch(word, here, canonical_target, &encoded)
                || !hf_inside(size, here - base, 4)) return HF_REFUSED;
            hf_put32(out + here - base, (uint32_t)encoded);
        }
    }
    for (int64_t s = 0; s < pointer_count; s++) {
        int64_t slot = pointer_slots[s], here, value;
        if (!hf_inside(size, slot - base, 4)) return HF_REFUSED;
        int64_t word = hf_le32(code + slot - base);
        if (!to_canonical(&runs, slot, &here) || !to_canonical(&runs, word, &value)
            || !hf_inside(size, here - base, 4) || value < 0 || value > 0xFFFFFFFF) return HF_REFUSED;
        hf_put32(out + here - base, (uint32_t)value);
    }
    for (int64_t h = 0; h < hole_count; h++) {
        int64_t start = hole_starts[h] > base ? hole_starts[h] : base;
        int64_t stop = hole_stops[h] < end ? hole_stops[h] : end;
        if (start < stop) {
            if ((stop - start) % 4) return HF_REFUSED;
            for (int64_t a = start; a < stop; a += 4) hf_put32(out + a - base, trap);
        }
    }
    return HF_DONE;
}
