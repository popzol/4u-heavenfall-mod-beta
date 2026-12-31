/* A shiny look painted by zones: the twins of core/gameplay/shiny/zones.py _maps, _painted and _fit, which say what each
   step is for. The places of a program's numbers are zones.py SETTINGS' and `program`'s; how many there are of each comes
   from Python and is checked against the names here. */

#include <stdlib.h>
#include <string.h>

#include "heavenfall_native.h"

enum { NEAR, GUIDE_EPS, BASE, BASE_EPS, SAT_FLOOR, FLOOR_SOFT, VAL_FLOOR, VAL_SOFT, SETTINGS };
enum { ALL, STRENGTH, BY_HUE, HUE_AT, HUE_WIDTH, HUE_CORE, BY_SAT, SAT_LOW, SAT_HIGH, BY_VAL, VAL_LOW, VAL_HIGH, EDGE,
       SPREAD, SHARPEN, HUE_SHIFT, TO_HUE, HUE, HUE_FROM, HUE_KEEP, SAT_MUL, TO_SAT, SAT, SAT_KEEP, SAT_ADD, VAL_MUL,
       VAL_ADD, DETAIL_LOW, DETAIL_HIGH, POINTS, CURVE, RULE = 54 };
enum { PLANES = 6, FULL = 4080, SIDE_MAX = 8192, RULES_MAX = 16, REACH_MAX = 64 };

static inline double low_of(double a, double b) { return a < b ? a : b; }
static inline double high_of(double a, double b) { return a > b ? a : b; }
static inline double clip(double x, double low, double high) { return x < low ? low : x > high ? high : x; }

/* math.floor of a double that fits an int64 (every one here is a hue or a hue / 60) */
static inline double floor_of(double x) {
    double whole = (double)(int64_t)x;
    return whole > x ? whole - 1.0 : whole;
}

static inline double smooth(double x) {
    x = clip(x, 0.0, 1.0);
    return x * x * (3.0 - 2.0 * x);
}

static inline double band(double x, double low, double high, double edge) {
    return smooth((x - (low - edge)) / edge) * smooth((high + edge - x) / edge);
}

static inline double short_way(double degrees) {
    degrees = degrees + 180.0;
    return degrees - 360.0 * floor_of(degrees / 360.0) - 180.0;
}

static inline void hsv(const double *c, double *hue, double *sat, double *val) {
    double r = c[0], g = c[1], b = c[2];
    double top = high_of(high_of(r, g), b), low = low_of(low_of(r, g), b), span = top - low, h = 0.0;
    if (span > 1e-9) {
        h = (top == r ? (g - b) / span : top == g ? (b - r) / span + 2.0 : (r - g) / span + 4.0) * 60.0;
        if (h < 0.0) h = h + 360.0;
    }
    *hue = h;
    *sat = top > 1e-9 ? span / top : 0.0;
    *val = top;
}

static inline double channel(double n, double hue, double sat, double val) {
    double k = n + hue / 60.0;
    k = k - 6.0 * floor_of(k / 6.0);
    return val - val * sat * clip(low_of(k, 4.0 - k), 0.0, 1.0);
}

static double curve(const double *rule, double x) {
    int count = (int)rule[POINTS];
    const double *p = rule + CURVE;
    if (x <= p[0]) return p[1];
    for (int i = 0; i + 1 < count; i++, p += 2)
        if (x <= p[2]) return p[1] + (p[3] - p[1]) * (x - p[0]) / high_of(p[2] - p[0], 1e-9);
    return p[1];
}

/* One pixel through one rule: `now` as the rules before left it, `source` as it was, `m` the rule's maps there */
static inline void change(const double *rule, double *now, const double *source, const double *m) {
    double weight = rule[STRENGTH], hue, sat, val, made[3];
    if (!rule[ALL]) {
        weight = clip(m[0] * source[0] + m[1] * source[1] + m[2] * source[2] + m[3], 0.0, 1.0);
        weight = smooth((weight - rule[SHARPEN]) / (1.0 - 2.0 * rule[SHARPEN]));
    }
    hsv(now, &hue, &sat, &val);
    hue = hue + rule[HUE_SHIFT];
    if (rule[TO_HUE]) hue = rule[HUE] + clip(rule[HUE_KEEP] * short_way(hue - rule[HUE_FROM]), -40.0, 40.0);
    sat = sat * rule[SAT_MUL];
    if (rule[TO_SAT]) sat = rule[SAT] + rule[SAT_KEEP] * (sat - rule[SAT]);
    sat = clip(sat + rule[SAT_ADD], 0.0, 1.0);
    if (rule[POINTS]) {
        double base = clip(m[4] * val + m[5], 0.0, 1.0), moved = curve(rule, base);
        val = moved + (val - base) * clip(moved / high_of(base, 0.03), rule[DETAIL_LOW], rule[DETAIL_HIGH]);
    }
    val = clip(val * rule[VAL_MUL] + rule[VAL_ADD], 0.0, 1.0);
    hue = hue - 360.0 * floor_of(hue / 360.0);
    made[0] = channel(5.0, hue, sat, val);
    made[1] = channel(3.0, hue, sat, val);
    made[2] = channel(1.0, hue, sat, val);
    for (int k = 0; k < 3; k++) now[k] = now[k] + weight * (made[k] - now[k]);
}

static double weight_of(const double *rule, const double *set, double hue, double sat, double val) {
    double weight = rule[STRENGTH];
    if (rule[BY_HUE]) {
        weight = weight * smooth((rule[HUE_WIDTH] - hf_fabs(short_way(hue - rule[HUE_AT])))
                                 / high_of(rule[HUE_WIDTH] - rule[HUE_CORE], 1e-6));
        if (!rule[BY_SAT]) weight = weight * smooth((sat - set[SAT_FLOOR]) / set[FLOOR_SOFT]);
        if (!rule[BY_VAL]) weight = weight * smooth((val - set[VAL_FLOOR]) / set[VAL_SOFT]);
    }
    if (rule[BY_SAT]) weight = weight * band(sat, rule[SAT_LOW], rule[SAT_HIGH], rule[EDGE]);
    if (rule[BY_VAL]) weight = weight * band(val, rule[VAL_LOW], rule[VAL_HIGH], rule[EDGE]);
    return weight;
}

/* The scratch of a picture's filters */
struct room {
    int64_t w, h;
    double *sums, *columns;                 /* a padded picture's sums; a row of it */
};

/* zones.py _box: the mean over the square of `r` pixels around each, the border repeated. `to` may be `from`. */
static void box(const struct room *room, const double *from, double *to, int64_t r) {
    int64_t w = room->w, h = room->h, n = 2 * r + 1, wide = w + n, high = h + n;
    double *sums = room->sums, *columns = room->columns, count = (double)(n * n);
    for (int64_t x = 0; x < wide; x++) columns[x] = 0.0;
    for (int64_t y = 0; y < high; y++) {
        int64_t row = y - (r + 1);
        const double *line = from + (row < 0 ? 0 : row >= h ? h - 1 : row) * w;
        double run = 0.0, *sum = sums + y * wide;
        for (int64_t x = 0; x < wide; x++) {
            int64_t at = x - (r + 1);
            columns[x] = columns[x] + line[at < 0 ? 0 : at >= w ? w - 1 : at];
            run = x ? run + columns[x] : columns[x];
            sum[x] = run;
        }
    }
    for (int64_t y = 0; y < h; y++) {
        const double *above = sums + y * wide, *below = sums + (y + n) * wide;
        for (int64_t x = 0; x < w; x++) to[y * w + x] = (below[x + n] - above[x + n] - below[x] + above[x]) / count;
    }
}

static int64_t reach(double pixels, double scale) {
    int64_t r = (int64_t)(pixels * scale + 0.5);
    return r < 1 ? 1 : r;
}

static int sound(int64_t width, int64_t height, const double *program, int64_t rules, int64_t settings, int64_t rule) {
    if (settings != SETTINGS || rule != RULE || width < 1 || height < 1 || width > SIDE_MAX || height > SIDE_MAX
        || rules < 0 || rules > RULES_MAX) return 0;
    for (int64_t i = 0; i < SETTINGS + rules * RULE; i++) if (!hf_finite(program[i]) || hf_fabs(program[i]) > 1e6) return 0;
    for (int64_t i = 0; i < rules; i++) {
        double points = program[SETTINGS + i * RULE + POINTS];
        if (points < 0 || points == 1 || CURVE + 2 * points > RULE || points != (double)(int64_t)points) return 0;
    }
    return 1;
}

/* zones.py _maps: `out` is rules x PLANES planes of width x height doubles */
HF_EXPORT int hf_zone_maps(const uint8_t *rgba, int64_t width, int64_t height, double scale, const double *program,
                           int64_t rules, int64_t settings, int64_t rule_size, double *out) {
    if (!sound(width, height, program, rules, settings, rule_size) || !(scale > 0.0 && scale <= 8.0)) return HF_REFUSED;
    int64_t count = width * height, most = reach(high_of(program[NEAR], program[BASE]), scale);
    for (int64_t i = 0; i < rules; i++) {
        int64_t r = reach(program[SETTINGS + i * RULE + SPREAD], scale);
        if (r > most) most = r;
    }
    if (most > REACH_MAX) return HF_REFUSED;
    enum { SOURCE = 0, HUES = 3, NOW = 6, MEAN = 9, PART = 12, WITH = 18, MADE = 21, LEVEL = 22, TEMP = 23, KINDS = 24 };
    int64_t wide = width + 2 * most + 1, high = height + 2 * most + 1;
    double *all = malloc(sizeof(double) * (size_t)(KINDS * count + wide * high + wide));
    if (!all) return HF_REFUSED;
    struct room room = {width, height, all + KINDS * count, all + KINDS * count + wide * high};
#define PLANE(k) (all + (k) * count)
    memset(out, 0, sizeof(double) * (size_t)(rules * PLANES * count));
    int64_t near = reach(program[NEAR], scale);
    for (int k = 0; k < 3; k++) {
        double *source = PLANE(SOURCE + k), *smoothed = PLANE(HUES + k);
        for (int64_t i = 0; i < count; i++) source[i] = rgba[4 * i + k] / 255.0;
        memcpy(PLANE(NOW + k), source, sizeof(double) * (size_t)count);
        box(&room, source, smoothed, near);
        box(&room, smoothed, smoothed, near);
    }
    for (int64_t i = 0; i < count; i++) {
        double c[3] = {PLANE(HUES)[i], PLANE(HUES + 1)[i], PLANE(HUES + 2)[i]};
        hsv(c, &PLANE(HUES)[i], &PLANE(HUES + 1)[i], &PLANE(HUES + 2)[i]);
    }
    for (int64_t number = 0; number < rules; number++) {
        const double *rule = program + SETTINGS + number * RULE;
        double *kept = out + number * PLANES * count, *temp = PLANE(TEMP);
        if (!rule[ALL]) {
            int64_t r = reach(rule[SPREAD], scale);
            static const int first[6] = {0, 0, 0, 1, 1, 2}, second[6] = {0, 1, 2, 1, 2, 2};
            for (int k = 0; k < 3; k++) box(&room, PLANE(SOURCE + k), PLANE(MEAN + k), r);
            for (int k = 0; k < 6; k++) {
                const double *a = PLANE(SOURCE + first[k]), *b = PLANE(SOURCE + second[k]);
                const double *ma = PLANE(MEAN + first[k]), *mb = PLANE(MEAN + second[k]);
                double *part = PLANE(PART + k), more = first[k] == second[k] ? program[GUIDE_EPS] : 0.0;
                for (int64_t i = 0; i < count; i++) temp[i] = a[i] * b[i];
                box(&room, temp, part, r);
                for (int64_t i = 0; i < count; i++) part[i] = part[i] - ma[i] * mb[i];
                if (first[k] == second[k]) for (int64_t i = 0; i < count; i++) part[i] = part[i] + more;
            }
            double *weight = PLANE(MADE), *level = PLANE(LEVEL);
            for (int64_t i = 0; i < count; i++)
                weight[i] = weight_of(rule, program, PLANE(HUES)[i], PLANE(HUES + 1)[i], PLANE(HUES + 2)[i]);
            box(&room, weight, level, r);
            for (int k = 0; k < 3; k++) {
                double *with = PLANE(WITH + k), *mean = PLANE(MEAN + k), *source = PLANE(SOURCE + k);
                for (int64_t i = 0; i < count; i++) temp[i] = source[i] * weight[i];
                box(&room, temp, with, r);
                for (int64_t i = 0; i < count; i++) with[i] = with[i] - mean[i] * level[i];
            }
            for (int64_t i = 0; i < count; i++) {
                double a = PLANE(PART)[i], b = PLANE(PART + 1)[i], c = PLANE(PART + 2)[i], d = PLANE(PART + 3)[i];
                double e = PLANE(PART + 4)[i], f = PLANE(PART + 5)[i];
                double i0 = d * f - e * e, i1 = c * e - b * f, i2 = b * e - c * d, whole = a * i0 + b * i1 + c * i2;
                double i3 = a * f - c * c, i4 = b * c - a * e, i5 = a * d - b * b;
                double x = PLANE(WITH)[i], y = PLANE(WITH + 1)[i], z = PLANE(WITH + 2)[i];
                double s0 = (i0 * x + i1 * y + i2 * z) / whole, s1 = (i1 * x + i3 * y + i4 * z) / whole;
                double s2 = (i2 * x + i4 * y + i5 * z) / whole;
                kept[i] = s0;
                kept[count + i] = s1;
                kept[2 * count + i] = s2;
                kept[3 * count + i] = level[i] - (s0 * PLANE(MEAN)[i] + s1 * PLANE(MEAN + 1)[i] + s2 * PLANE(MEAN + 2)[i]);
            }
            for (int k = 0; k < 4; k++) box(&room, kept + k * count, kept + k * count, r);
        }
        if (rule[POINTS]) {
            int64_t r = reach(program[BASE], scale);
            double *top = PLANE(MADE), *level = PLANE(LEVEL), *slope = kept + 4 * count, *rest = kept + 5 * count;
            for (int64_t i = 0; i < count; i++)
                top[i] = high_of(high_of(PLANE(NOW)[i], PLANE(NOW + 1)[i]), PLANE(NOW + 2)[i]);
            box(&room, top, level, r);
            for (int64_t i = 0; i < count; i++) temp[i] = top[i] * top[i];
            box(&room, temp, temp, r);
            for (int64_t i = 0; i < count; i++) {
                double varies = temp[i] - level[i] * level[i];
                slope[i] = varies / (varies + program[BASE_EPS]);
                rest[i] = level[i] - slope[i] * level[i];
            }
            box(&room, slope, slope, r);
            box(&room, rest, rest, r);
        }
        for (int64_t i = 0; i < count; i++) {
            double now[3], source[3], m[PLANES];
            for (int k = 0; k < 3; k++) {
                now[k] = PLANE(NOW + k)[i];
                source[k] = PLANE(SOURCE + k)[i];
            }
            for (int k = 0; k < PLANES; k++) m[k] = kept[k * count + i];
            change(rule, now, source, m);
            for (int k = 0; k < 3; k++) PLANE(NOW + k)[i] = now[k];
        }
    }
#undef PLANE
    free(all);
    return HF_DONE;
}

/* Where pixel `at` of `count` falls among `have` samples: the first of the two around it and how far past it */
static inline double place(int64_t at, int64_t count, int64_t have, int64_t *first, int64_t *next) {
    double x = clip(((double)at + 0.5) * (double)have / (double)count - 0.5, 0.0, (double)have - 1.0);
    *first = (int64_t)x;
    *next = *first + 1 < have ? *first + 1 : have - 1;
    return x - (double)*first;
}

/* zones.py _painted: `out` is three u16 a pixel; the maps are rules x PLANES planes of across x down doubles */
HF_EXPORT int hf_zone_paint(const uint8_t *rgba, int64_t width, int64_t height, int64_t upside_down, const double *maps,
                            int64_t across, int64_t down, const double *program, int64_t rules, int64_t settings,
                            int64_t rule_size, uint16_t *out) {
    if (!sound(width, height, program, rules, settings, rule_size) || across < 1 || down < 1 || across > SIDE_MAX
        || down > SIDE_MAX) return HF_REFUSED;
    int64_t count = across * down;
    for (int64_t y = 0; y < height; y++) {
        int64_t y0, y1;
        double below = place(upside_down ? height - 1 - y : y, height, down, &y0, &y1);
        for (int64_t x = 0; x < width; x++) {
            int64_t x0, x1;
            double right = place(x, width, across, &x0, &x1), source[3], now[3], m[PLANES] = {0};
            const uint8_t *pixel = rgba + (y * width + x) * 4;
            for (int k = 0; k < 3; k++) now[k] = source[k] = pixel[k] / 255.0;
            for (int64_t number = 0; number < rules; number++) {
                const double *rule = program + SETTINGS + number * RULE, *kept = maps + number * PLANES * count;
                for (int k = rule[ALL] ? 4 : 0; k < (rule[POINTS] ? PLANES : 4); k++) {
                    const double *plane = kept + k * count, *above = plane + y0 * across, *under = plane + y1 * across;
                    double a = above[x0] * (1.0 - right) + above[x1] * right;
                    double b = under[x0] * (1.0 - right) + under[x1] * right;
                    m[k] = a * (1.0 - below) + b * below;
                }
                change(rule, now, source, m);
            }
            for (int k = 0; k < 3; k++)
                out[(y * width + x) * 3 + k] = (uint16_t)(clip(now[k], 0.0, 1.0) * (double)FULL + 0.5);
        }
    }
    return HF_DONE;
}

static const int MODIFIERS[8][2] = {{2, 8}, {5, 17}, {9, 29}, {13, 42}, {18, 60}, {24, 80}, {33, 106}, {47, 183}};

/* The best colour (`bits` a channel) and modifiers for eight pixels: `want` their colours, `index` their two bits */
static void half_of(const int (*want)[3], const int *index, int bits, int colour[3], int *modifiers) {
    int64_t best = -1;
    int top = (1 << bits) - 1;
    for (int number = 0; number < 8; number++) {
        int small = MODIFIERS[number][0] * 16, large = MODIFIERS[number][1] * 16;
        int off[4] = {small, large, -small, -large}, value[3];
        int64_t miss = 0;
        for (int k = 0; k < 3; k++) {
            int64_t total = 0;
            for (int i = 0; i < 8; i++) total += want[i][k] - off[index[i]];
            total = total < 0 ? 0 : total > 8 * FULL ? 8 * FULL : total;
            value[k] = (int)((2 * total * top + 8 * FULL) / (16 * FULL));
            int wide = (bits == 5 ? value[k] * 8 + value[k] / 4 : value[k] * 17) * 16;
            for (int i = 0; i < 8; i++) {
                int made = wide + off[index[i]];
                made = (made < 0 ? 0 : made > FULL ? FULL : made) - want[i][k];
                miss += (int64_t)made * made;
            }
        }
        if (best < 0 || miss < best) {
            best = miss;
            *modifiers = number;
            for (int k = 0; k < 3; k++) colour[k] = value[k];
        }
    }
}

/* zones.py _fit: the high colour word of each block of a level (whole tiles), made again for the painted pixels
   `target`; a block none of whose pixels moved `untouched` from `rgba`'s keeps its own */
HF_EXPORT int hf_zone_fit(const uint8_t *blocks, int64_t size, int64_t width, int64_t height, int64_t alpha,
                          const uint8_t *rgba, const uint16_t *target, int64_t untouched, uint8_t *out) {
    if (width < 8 || height < 8 || width > SIDE_MAX || height > SIDE_MAX || width % 8 || height % 8) return HF_REFUSED;
    int64_t step = alpha ? 16 : 8, count = width / 4 * (height / 4), tiles = width / 8;
    if (size != count * step) return HF_REFUSED;
    for (int64_t number = 0; number < count; number++) {
        const uint8_t *block = blocks + number * step + step - 8;
        uint32_t low = hf_le32(block), high = hf_le32(block + 4), made;
        int64_t left = (number / 4 % tiles * 2 + (number & 1)) * 4, above = (number / 4 / tiles * 2 + (number >> 1 & 1)) * 4;
        int want[2][8][3], index[2][8], have[2] = {0, 0}, moved = 0;
        for (int i = 0; i < 16; i++) {
            int x = i / 4, y = i % 4, half = (high & 1 ? y : x) >= 2, at = have[half]++;
            int64_t pixel = (above + y) * width + left + x;
            index[half][at] = (int)((low >> (i + 16) & 1) * 2 + (low >> i & 1));
            for (int k = 0; k < 3; k++) {
                int value = target[pixel * 3 + k], change_ = value - rgba[pixel * 4 + k] * 16;
                want[half][at][k] = value;
                change_ = change_ < 0 ? -change_ : change_;
                if (change_ > moved) moved = change_;
            }
        }
        if (moved < untouched) {
            made = high;
        } else {
            int a[3], b[3], first, second, near = 1;
            half_of(want[0], index[0], 5, a, &first);
            half_of(want[1], index[1], 5, b, &second);
            for (int k = 0; k < 3; k++) near = near && b[k] - a[k] >= -4 && b[k] - a[k] <= 3;
            if (near) {
                made = 2;
                for (int k = 0; k < 3; k++)
                    made |= (uint32_t)a[k] << (27 - 8 * k) | ((uint32_t)(b[k] - a[k]) & 7) << (24 - 8 * k);
            } else {
                half_of(want[0], index[0], 4, a, &first);
                half_of(want[1], index[1], 4, b, &second);
                made = 0;
                for (int k = 0; k < 3; k++) made |= (uint32_t)a[k] << (28 - 8 * k) | (uint32_t)b[k] << (24 - 8 * k);
            }
            made |= (uint32_t)first << 5 | (uint32_t)second << 2 | (high & 1);
        }
        hf_put32(out + 4 * number, made);
    }
    return HF_DONE;
}

/* zones.py _bytes_of: painted channels as 8 bits each, with `rgba`'s alpha */
HF_EXPORT int hf_zone_bytes(const uint16_t *target, const uint8_t *rgba, int64_t pixels, uint8_t *out) {
    for (int64_t i = 0; i < pixels; i++) {
        for (int k = 0; k < 3; k++) out[4 * i + k] = (uint8_t)((target[3 * i + k] + 8) >> 4);
        out[4 * i + 3] = rgba[4 * i + 3];
    }
    return HF_DONE;
}
