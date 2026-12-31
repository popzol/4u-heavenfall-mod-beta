/* Texture pictures: the twins of core/game/files/gui/png.py _unfiltered (over a whole picture), of
   core/game/files/gui/tex.py _etc_rgba and of the colour table's Python (kernels.lattice_rgba). Integer arithmetic
   only. */

#include "heavenfall_native.h"

/* A PNG's inflated stream (`height` rows of a filter byte and `stride` bytes, `bpp` 3 or 4 bytes a pixel) as RGBA
   rows, alpha 255 where the picture has none. Refused: a filter type over 4, sizes that do not add up. */
HF_EXPORT int hf_png_unfilter(const uint8_t *raw, int64_t raw_len, uint8_t *out, int64_t width, int64_t height,
                              int64_t bpp) {
    if (width < 1 || height < 1 || width > 65536 || height > 65536 || (bpp != 3 && bpp != 4)) return HF_REFUSED;
    int64_t stride = width * bpp;
    if (raw_len != height * (stride + 1)) return HF_REFUSED;
    for (int64_t y = 0; y < height; y++) {
        const uint8_t *row = raw + y * (stride + 1) + 1;
        uint8_t *to = out + y * width * 4, *above = y ? to - width * 4 : 0;
        uint8_t kind = row[-1];
        if (kind > 4) return HF_REFUSED;
        for (int64_t x = 0; x < width; x++) {
            for (int64_t c = 0; c < bpp; c++) {
                int a = x ? to[(x - 1) * 4 + c] : 0;
                int b = above ? above[x * 4 + c] : 0;
                int d = (x && above) ? above[(x - 1) * 4 + c] : 0;
                int predicted = 0;
                if (kind == 1) predicted = a;
                else if (kind == 2) predicted = b;
                else if (kind == 3) predicted = (a + b) / 2;
                else if (kind == 4) {
                    int p = a + b - d;
                    int pa = p > a ? p - a : a - p, pb = p > b ? p - b : b - p, pc = p > d ? p - d : d - p;
                    predicted = (pa <= pb && pa <= pc) ? a : pb <= pc ? b : d;
                }
                to[x * 4 + c] = (uint8_t)(row[x * bpp + c] + predicted);
            }
            if (bpp == 3) to[x * 4 + 3] = 255;
        }
    }
    return HF_DONE;
}

/* The ETC1 intensity modifiers per table (small, large): the format's. */
static const int HF_ETC_MODIFIERS[8][2] = {{2, 8}, {5, 17}, {9, 29}, {13, 42}, {18, 60}, {24, 80}, {33, 106},
                                           {47, 183}};

static inline uint8_t hf_clamp8(int v) { return (uint8_t)(v < 0 ? 0 : v > 255 ? 255 : v); }

/* ETC1 (8 bytes a block) or ETC1A4 (8 of alpha first) blocks of a `width` x `height` picture, both multiples of 8,
   as RGBA rows from the top: tiles of 8 x 8 row by row, four blocks a tile in Z order. */
HF_EXPORT int hf_etc1_rgba(const uint8_t *blocks, int64_t size, uint8_t *out, int64_t width, int64_t height,
                           int64_t with_alpha) {
    if (width < 8 || height < 8 || width > 65536 || height > 65536 || width % 8 || height % 8) return HF_REFUSED;
    int64_t step = with_alpha ? 16 : 8, count = width / 4 * (height / 4);
    if (size != count * step) return HF_REFUSED;
    for (int64_t number = 0; number < count; number++) {
        const uint8_t *at = blocks + number * step;
        uint64_t alpha = ~(uint64_t)0;
        if (with_alpha) {
            alpha = (uint64_t)hf_le32(at) | (uint64_t)hf_le32(at + 4) << 32;
            at += 8;
        }
        uint32_t low = hf_le32(at), high = hf_le32(at + 4);
        int colours[2][3];
        for (int c = 0; c < 3; c++) {
            if (high & 2) {
                int base = (high >> (27 - 8 * c)) & 31, delta = (high >> (24 - 8 * c)) & 7;
                int second = (base + (delta > 3 ? delta - 8 : delta)) & 31;
                colours[0][c] = base << 3 | base >> 2;
                colours[1][c] = second << 3 | second >> 2;
            } else {
                colours[0][c] = (int)((high >> (28 - 8 * c)) & 15) * 17;
                colours[1][c] = (int)((high >> (24 - 8 * c)) & 15) * 17;
            }
        }
        int tables[2] = {(int)((high >> 5) & 7), (int)((high >> 2) & 7)};
        int64_t tile = number >> 2;
        int64_t left = (tile % (width / 8)) * 8 + (number & 1) * 4;
        int64_t top = (tile / (width / 8)) * 8 + ((number >> 1) & 1) * 4;
        for (int i = 0; i < 16; i++) {
            int x = i >> 2, y = i & 3;
            int part = (high & 1) ? y >= 2 : x >= 2;
            int index = (int)(((low >> (16 + i)) & 1) << 1 | ((low >> i) & 1));
            int modifier = HF_ETC_MODIFIERS[tables[part]][index & 1] * (index >= 2 ? -1 : 1);
            uint8_t *to = out + ((top + y) * width + left + x) * 4;
            for (int c = 0; c < 3; c++) to[c] = hf_clamp8(colours[part][c] + modifier);
            to[3] = (uint8_t)(((alpha >> (4 * i)) & 15) * 17);
        }
    }
    return HF_DONE;
}

/* The rectangle [x0, x1) x [y0, y1) of the RGBA picture `src` (`width` wide, `size` bytes) through a 16 x 16 x 16
   table of RGB565 entries (8,192 bytes, red highest) into the same place of `dst`: tetrahedral interpolation between
   the entries at the colours 17 n, on the 5 high bits of each channel of an entry; alpha copied. */
HF_EXPORT int hf_lattice_rgba(const uint8_t *src, uint8_t *dst, int64_t size, int64_t width, int64_t x0, int64_t y0,
                              int64_t x1, int64_t y1, const uint8_t *table) {
    if (width < 1 || width > 65536 || size < 0 || size % (width * 4)) return HF_REFUSED;
    if (x0 < 0 || y0 < 0 || x1 < x0 || y1 < y0 || x1 > width || y1 > size / (width * 4)) return HF_REFUSED;
    uint8_t nodes[4096][3];
    for (int i = 0; i < 4096; i++) {
        uint32_t entry = hf_le16(table + 2 * i);
        nodes[i][0] = (uint8_t)(entry >> 11);
        nodes[i][1] = (uint8_t)((entry >> 6) & 31);
        nodes[i][2] = (uint8_t)(entry & 31);
    }
    static const int STRIDES[3] = {256, 16, 1};
    for (int64_t y = y0; y < y1; y++) {
        for (int64_t x = x0; x < x1; x++) {
            int64_t at = (y * width + x) * 4;
            int frac[3], step[3], base = 0;
            for (int c = 0; c < 3; c++) {
                int index = src[at + c] / 17;
                frac[c] = src[at + c] % 17;
                step[c] = frac[c] ? STRIDES[c] : 0;       /* 255 sits on the last entry: nothing past it */
                base += index * STRIDES[c];
            }
            /* the channels by falling fraction, ties in channel order */
            int first = 0, second = 1, third = 2, swap;
            if (frac[second] > frac[first]) { swap = first; first = second; second = swap; }
            if (frac[third] > frac[second]) { swap = second; second = third; third = swap; }
            if (frac[second] > frac[first]) { swap = first; first = second; second = swap; }
            int one = base + step[first], two = one + step[second], three = two + step[third];
            int w0 = 17 - frac[first], w1 = frac[first] - frac[second], w2 = frac[second] - frac[third];
            int w3 = frac[third];
            for (int c = 0; c < 3; c++) {
                int sum = w0 * nodes[base][c] + w1 * nodes[one][c] + w2 * nodes[two][c] + w3 * nodes[three][c];
                dst[at + c] = (uint8_t)((sum * 255 + 263) / 527);
            }
            dst[at + 3] = src[at + 3];
        }
    }
    return HF_DONE;
}
