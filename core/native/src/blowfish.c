/* MH4U's save cipher: the twins of core/save/crypt.py, Blowfish._ecb (ECB over each 8-byte block, its halves read
   and written as little-endian words, the game's order) and _xor_stream (every u16 from offset 4 XORed with the
   game's key stream). The P-array (18 words) and the S-boxes (4 x 256 words, one after the other) come from Python,
   which keeps the key schedule; the stream's multiplier and modulus too. Refused: a size that is not a multiple of 8
   (the twin raises), a modulus that would make a key byte over 0xFF (the twin raises), a seed or multiplier whose
   product would not fit in 64 bits. */

#include "heavenfall_native.h"

static inline uint32_t hf_blowfish_f(const uint32_t *s, uint32_t x) {
    return ((s[x >> 24] + s[256 + ((x >> 16) & 0xFF)]) ^ s[512 + ((x >> 8) & 0xFF)]) + s[768 + (x & 0xFF)];
}

HF_EXPORT int hf_blowfish_ecb(const uint32_t *p, const uint32_t *s, uint8_t *data, int64_t size, int64_t decrypt) {
    if (size < 0 || size % 8) return HF_REFUSED;
    for (int64_t at = 0; at < size; at += 8) {
        uint32_t left = hf_le32(data + at), right = hf_le32(data + at + 4), swap;
        uint32_t out_left, out_right;
        if (decrypt) {
            for (int i = 17; i > 1; i--) {
                left ^= p[i];
                right ^= hf_blowfish_f(s, left);
                swap = left; left = right; right = swap;
            }
            out_left = right ^ p[0];
            out_right = left ^ p[1];
        } else {
            for (int i = 0; i < 16; i++) {
                left ^= p[i];
                right ^= hf_blowfish_f(s, left);
                swap = left; left = right; right = swap;
            }
            out_left = right ^ p[17];
            out_right = left ^ p[16];
        }
        hf_put32(data + at, out_left);
        hf_put32(data + at + 4, out_right);
    }
    return HF_DONE;
}

HF_EXPORT int hf_xor_stream(uint8_t *data, int64_t size, int64_t seed, int64_t multiplier, int64_t modulus) {
    if (modulus < 1 || modulus > 0x10000 || multiplier < 0 || multiplier > 0x100000 || seed > ((int64_t)1 << 40))
        return HF_REFUSED;
    uint64_t key = seed < 1 ? 1 : (uint64_t)seed;
    for (int64_t offset = 4; offset < size - 1; offset += 2) {
        key = (key < 1 ? 1 : key) * (uint64_t)multiplier % (uint64_t)modulus;
        data[offset] ^= (uint8_t)(key & 0xFF);
        data[offset + 1] ^= (uint8_t)(key >> 8);
    }
    return HF_DONE;
}
