/* Nintendo's bottom-up LZ77 of a compressed ExeFS code: the twin of core/game/executable/extract.py, _blz_decompress.
   `out` (out_size bytes) holds `data` (size bytes) followed by zeros, as the Python twin starts it; the stream is
   read from the end of `data` downwards and written from the end of `out` downwards. Refused: a footer that does not
   fit, or a read or write outside its buffer (Python would wrap a negative index or resize the output). */

#include "heavenfall_native.h"

HF_EXPORT int hf_blz_decompress(const uint8_t *data, int64_t size, uint8_t *out, int64_t out_size) {
    if (size < 8 || out_size < size) return HF_REFUSED;
    uint32_t top_and_bottom = hf_le32(data + size - 8);
    int64_t header_len = top_and_bottom >> 24;
    int64_t compressed_len = top_and_bottom & 0xFFFFFF;
    int64_t src = size - header_len;
    int64_t dst = out_size;
    int64_t end = size - compressed_len;
    while (src > end) {
        src -= 1;
        if (src < 0 || src >= size) return HF_REFUSED;
        uint32_t flags = data[src];
        for (int bit = 0; bit < 8; bit++) {
            if (src <= end) break;
            if (flags & 0x80) {
                src -= 2;
                if (src < 0) return HF_REFUSED;
                uint32_t pair = hf_le16(data + src);
                int64_t length = (pair >> 12) + 3;
                int64_t distance = (pair & 0x0FFF) + 3;
                if (distance >= length) {           /* the copy does not overlap itself */
                    dst -= length;
                    if (dst < 0 || dst + distance + length > out_size) return HF_REFUSED;
                    for (int64_t i = 0; i < length; i++) out[dst + i] = out[dst + distance + i];
                } else {
                    for (int64_t i = 0; i < length; i++) {
                        dst -= 1;
                        if (dst < 0 || dst + distance >= out_size) return HF_REFUSED;
                        out[dst] = out[dst + distance];
                    }
                }
            } else {
                src -= 1;
                dst -= 1;
                if (src < 0 || dst < 0) return HF_REFUSED;
                out[dst] = data[src];
            }
            flags <<= 1;
        }
    }
    return HF_DONE;
}
