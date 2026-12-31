/* CityHash64 (CityHash v1.1): the twin of core/install/cityhash.py, which names an emulator's custom textures.

   Copyright (c) 2011 Google, Inc.

   Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
   documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
   rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
   permit persons to whom the Software is furnished to do so, subject to the following conditions:

   The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
   Software.

   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
   THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
   CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
   IN THE SOFTWARE. */

#include "heavenfall_native.h"

#define CITY_K0 0xC3A5C85C97CB3127ULL
#define CITY_K1 0xB492B66FBE98F273ULL
#define CITY_K2 0x9AE16A3B2F90404FULL
#define CITY_MUL 0x9DDFEA08EB382D69ULL

typedef struct { uint64_t a, b; } city_pair;

static inline uint64_t city_fetch32(const uint8_t *p) { return hf_le32(p); }

static inline uint64_t city_fetch64(const uint8_t *p) {
    return (uint64_t)hf_le32(p) | (uint64_t)hf_le32(p + 4) << 32;
}

static inline uint64_t city_rotate(uint64_t v, int shift) { return shift ? v >> shift | v << (64 - shift) : v; }

static inline uint64_t city_mix(uint64_t v) { return v ^ v >> 47; }

static inline uint64_t city_hash16(uint64_t u, uint64_t v, uint64_t mul) {
    uint64_t a = (u ^ v) * mul;
    a ^= a >> 47;
    uint64_t b = (v ^ a) * mul;
    b ^= b >> 47;
    return b * mul;
}

static uint64_t city_0_to_16(const uint8_t *s, uint64_t len) {
    if (len >= 8) {
        uint64_t mul = CITY_K2 + len * 2;
        uint64_t a = city_fetch64(s) + CITY_K2, b = city_fetch64(s + len - 8);
        uint64_t c = city_rotate(b, 37) * mul + a, d = (city_rotate(a, 25) + b) * mul;
        return city_hash16(c, d, mul);
    }
    if (len >= 4) {
        uint64_t mul = CITY_K2 + len * 2;
        return city_hash16(len + (city_fetch32(s) << 3), city_fetch32(s + len - 4), mul);
    }
    if (len > 0) {
        uint64_t y = (uint64_t)s[0] + ((uint64_t)s[len >> 1] << 8), z = len + ((uint64_t)s[len - 1] << 2);
        return city_mix(y * CITY_K2 ^ z * CITY_K0) * CITY_K2;
    }
    return CITY_K2;
}

static uint64_t city_17_to_32(const uint8_t *s, uint64_t len) {
    uint64_t mul = CITY_K2 + len * 2;
    uint64_t a = city_fetch64(s) * CITY_K1, b = city_fetch64(s + 8);
    uint64_t c = city_fetch64(s + len - 8) * mul, d = city_fetch64(s + len - 16) * CITY_K2;
    return city_hash16(city_rotate(a + b, 43) + city_rotate(c, 30) + d, a + city_rotate(b + CITY_K2, 18) + c, mul);
}

static uint64_t city_33_to_64(const uint8_t *s, uint64_t len) {
    uint64_t mul = CITY_K2 + len * 2;
    uint64_t a = city_fetch64(s) * CITY_K2, b = city_fetch64(s + 8);
    uint64_t c = city_fetch64(s + len - 24), d = city_fetch64(s + len - 32);
    uint64_t e = city_fetch64(s + 16) * CITY_K2, f = city_fetch64(s + 24) * 9;
    uint64_t g = city_fetch64(s + len - 8), h = city_fetch64(s + len - 16) * mul;
    uint64_t u = city_rotate(a + g, 43) + (city_rotate(b, 30) + c) * 9;
    uint64_t v = ((a + g) ^ d) + f + 1;
    uint64_t w = __builtin_bswap64((u + v) * mul) + h;
    uint64_t x = city_rotate(e + f, 42) + c;
    uint64_t y = (__builtin_bswap64((v + w) * mul) + g) * mul;
    uint64_t z = e + f + c;
    a = __builtin_bswap64((x + z) * mul + y) + b;
    b = city_mix((z + a) * mul + d + h) * mul;
    return b + x;
}

static city_pair city_weak32(const uint8_t *s, uint64_t a, uint64_t b) {
    uint64_t w = city_fetch64(s), x = city_fetch64(s + 8), y = city_fetch64(s + 16), z = city_fetch64(s + 24);
    a += w;
    b = city_rotate(b + a + z, 21);
    uint64_t c = a;
    a += x + y;
    b += city_rotate(a, 44);
    city_pair out = {a + z, b + c};
    return out;
}

static uint64_t city_64(const uint8_t *s, uint64_t len) {
    if (len <= 16) return city_0_to_16(s, len);
    if (len <= 32) return city_17_to_32(s, len);
    if (len <= 64) return city_33_to_64(s, len);
    uint64_t x = city_fetch64(s + len - 40);
    uint64_t y = city_fetch64(s + len - 16) + city_fetch64(s + len - 56);
    uint64_t z = city_hash16(city_fetch64(s + len - 48) + len, city_fetch64(s + len - 24), CITY_MUL);
    city_pair v = city_weak32(s + len - 64, len, z);
    city_pair w = city_weak32(s + len - 32, y + CITY_K1, x);
    x = x * CITY_K1 + city_fetch64(s);
    for (uint64_t at = 0; at < ((len - 1) & ~(uint64_t)63); at += 64) {
        x = city_rotate(x + y + v.a + city_fetch64(s + at + 8), 37) * CITY_K1;
        y = city_rotate(y + v.b + city_fetch64(s + at + 48), 42) * CITY_K1;
        x ^= w.b;
        y += v.a + city_fetch64(s + at + 40);
        z = city_rotate(z + w.a, 33) * CITY_K1;
        v = city_weak32(s + at, v.b * CITY_K1, x + w.a);
        w = city_weak32(s + at + 32, z + w.b, y + city_fetch64(s + at + 16));
        uint64_t swap = z;
        z = x;
        x = swap;
    }
    return city_hash16(city_hash16(v.a, w.a, CITY_MUL) + city_mix(y) * CITY_K1 + z,
                       city_hash16(v.b, w.b, CITY_MUL) + x, CITY_MUL);
}

HF_EXPORT int hf_city_hash64(const uint8_t *data, int64_t size, uint64_t *out) {
    if (size < 0) return HF_REFUSED;
    *out = city_64(data, (uint64_t)size);
    return HF_DONE;
}
