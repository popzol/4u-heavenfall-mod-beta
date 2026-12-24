/* The Felyne helm's fitting (core/equipment/mhgen/felyne_face.py): how many face samples lie on each mesh of a MOD
   (hf_coplanar_counts, the twin of world_meshes + _samples_on as coplanar_counts uses them) and the meshes sunk
   behind their own front (hf_sink_meshes, the twin of sink_meshes + sunk_positions), both read straight from the
   MOD. MOD v0xE6 as far as this needs it: u16 bone count (+6) and mesh count (+8); u32 offsets of the bones (+0x28),
   the 0x30-byte mesh records (+0x34), the vertex buffer (+0x38) and the index buffer (+0x3C); after the bones a rest
   and an inverse bind matrix each (64 bytes). Refused: a read outside the file, a vertex format not in `formats`, a
   position or result that is not finite, an index Python would refuse, a division by zero in _closest. */

#include <stdlib.h>
#include "heavenfall_native.h"

#define MOD_COUNTS 6
#define MOD_BONES 0x28
#define MOD_MESHES 0x34
#define MOD_VERTICES 0x38
#define MOD_INDICES 0x3C
#define MATRIX_SIZE 64
#define MESH_SIZE 0x30
#define NORMAL_EPSILON 1e-12        /* _unit_normal: a triangle shorter than this has no normal */

typedef struct {
    const uint8_t *data;
    int64_t size, bone_count, mesh_count, bones, table, vertices, indices;
} mod_file;

typedef struct {
    int64_t count, tag, stride, base, buffer, fmt, first, length;
} mesh_record;

static double f32_at(const uint8_t *p) {
    union { uint32_t u; float f; } v;
    v.u = hf_le32(p);
    return (double)v.f;
}

static int mod_open(mod_file *mod, const uint8_t *data, int64_t size) {
    mod->data = data;
    mod->size = size;
    if (!hf_inside(size, MOD_COUNTS, 4) || !hf_inside(size, MOD_BONES, 4) || !hf_inside(size, MOD_INDICES, 4))
        return 0;
    mod->bone_count = hf_le16(data + MOD_COUNTS);
    mod->mesh_count = hf_le16(data + MOD_COUNTS + 2);
    mod->bones = hf_le32(data + MOD_BONES);
    mod->table = hf_le32(data + MOD_MESHES);
    mod->vertices = hf_le32(data + MOD_VERTICES);
    mod->indices = hf_le32(data + MOD_INDICES);
    return 1;
}

static int format_known(int64_t fmt, const uint32_t *formats, int64_t format_count) {
    for (int64_t i = 0; i < format_count; i++)
        if (formats[i] == fmt) return 1;
    return 0;
}

/* The mesh's count and tag (+2), and with `whole` its stride (+0x0A) and the five words at +0x0C. */
static int mesh_at(const mod_file *mod, int64_t mesh, int whole, mesh_record *m) {
    int64_t at = mod->table + MESH_SIZE * mesh;
    if (!hf_inside(mod->size, at + 2, 4)) return 0;
    m->count = hf_le16(mod->data + at + 2);
    m->tag = hf_le16(mod->data + at + 4);
    if (!whole) return 1;
    if (!hf_inside(mod->size, at + 0x0A, 1) || !hf_inside(mod->size, at + 0x0C, 20)) return 0;
    m->stride = mod->data[at + 0x0A];
    const uint8_t *words = mod->data + at + 0x0C;
    m->base = hf_le32(words);
    m->buffer = hf_le32(words + 4);
    m->fmt = hf_le32(words + 8);
    m->first = hf_le32(words + 12);
    m->length = hf_le32(words + 16);
    return 1;
}

/* The mesh's positions as doubles (three floats at the start of each vertex), `count` of them; 0 if one is outside
   the file or not finite. */
static int read_positions(const mod_file *mod, const mesh_record *m, double *out) {
    for (int64_t k = 0; k < m->count; k++) {
        int64_t at = mod->vertices + m->buffer + m->stride * (m->base + k);
        if (!hf_inside(mod->size, at, 12)) return 0;
        for (int axis = 0; axis < 3; axis++) {
            out[3 * k + axis] = f32_at(mod->data + at + 4 * axis);
            if (!hf_finite(out[3 * k + axis])) return 0;
        }
    }
    return 1;
}

/* The strip's indices minus the mesh's base (Python ints: negative ones possible), in a new array (free it); NULL
   when the strip lies outside the file. */
static int64_t *read_strip(const mod_file *mod, const mesh_record *m) {
    int64_t at = mod->indices + 2 * m->first;
    if (!hf_inside(mod->size, at, 2 * m->length)) return NULL;
    int64_t *out = malloc(sizeof(int64_t) * (size_t)(m->length ? m->length : 1));
    for (int64_t i = 0; out && i < m->length; i++) out[i] = (int64_t)hf_le16(mod->data + at + 2 * i) - m->base;
    return out;
}

/* ----- coplanar counts -------------------------------------------------------------------------------------------- */

typedef struct {
    int64_t a, b, c;
    int64_t low[3], high[3];        /* the box grown by the margin, in grid cells */
    int has_normal;
    double normal[3];
} triangle;

/* felyne_face._closest, in its order of operations; 0 on a division by zero (Python raises). */
static int closest(const double *p, const double *a, const double *b, const double *c, double *q) {
    double px = p[0], py = p[1], pz = p[2], ax = a[0], ay = a[1], az = a[2];
    double bx = b[0], by = b[1], bz = b[2], cx = c[0], cy = c[1], cz = c[2];
    double abx = bx - ax, aby = by - ay, abz = bz - az, acx = cx - ax, acy = cy - ay, acz = cz - az;
    double apx = px - ax, apy = py - ay, apz = pz - az;
    double d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz;
    if (d1 <= 0 && d2 <= 0) { q[0] = ax; q[1] = ay; q[2] = az; return 1; }
    double bpx = px - bx, bpy = py - by, bpz = pz - bz;
    double d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz;
    if (d3 >= 0 && d4 <= d3) { q[0] = bx; q[1] = by; q[2] = bz; return 1; }
    double vc = d1 * d4 - d3 * d2;
    if (vc <= 0 && d1 >= 0 && d3 <= 0) {
        double divisor = d1 - d3;
        if (divisor == 0) return 0;
        double t = d1 / divisor;
        q[0] = ax + t * abx; q[1] = ay + t * aby; q[2] = az + t * abz;
        return 1;
    }
    double cpx = px - cx, cpy = py - cy, cpz = pz - cz;
    double d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz;
    if (d6 >= 0 && d5 <= d6) { q[0] = cx; q[1] = cy; q[2] = cz; return 1; }
    double vb = d5 * d2 - d1 * d6;
    if (vb <= 0 && d2 >= 0 && d6 <= 0) {
        double divisor = d2 - d6;
        if (divisor == 0) return 0;
        double t = d2 / divisor;
        q[0] = ax + t * acx; q[1] = ay + t * acy; q[2] = az + t * acz;
        return 1;
    }
    double va = d3 * d6 - d5 * d4;
    if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
        double divisor = (d4 - d3) + (d5 - d6);
        if (divisor == 0) return 0;
        double t = (d4 - d3) / divisor;
        q[0] = bx + t * (cx - bx); q[1] = by + t * (cy - by); q[2] = bz + t * (cz - bz);
        return 1;
    }
    double sum = va + vb + vc;
    if (sum == 0) return 0;
    double total = 1 / sum;
    double v = vb * total, w = vc * total;
    q[0] = ax + abx * v + acx * w; q[1] = ay + aby * v + acy * w; q[2] = az + abz * v + acz * w;
    return 1;
}

/* felyne_face._unit_normal */
static void unit_normal(const double *a, const double *b, const double *c, triangle *t) {
    double ab0 = b[0] - a[0], ab1 = b[1] - a[1], ab2 = b[2] - a[2];
    double ac0 = c[0] - a[0], ac1 = c[1] - a[1], ac2 = c[2] - a[2];
    double n0 = ab1 * ac2 - ab2 * ac1, n1 = ab2 * ac0 - ab0 * ac2, n2 = ab0 * ac1 - ab1 * ac0;
    double length = hf_sqrt(n0 * n0 + n1 * n1 + n2 * n2);
    t->has_normal = length > NORMAL_EPSILON;
    if (t->has_normal) { t->normal[0] = n0 / length; t->normal[1] = n1 / length; t->normal[2] = n2 / length; }
}

/* felyne_face._samples_on over one mesh: `points` (count x 3), `triangles`. 0 when Python would raise. */
static int samples_on(const double *points, int64_t point_count, triangle *triangles, int64_t triangle_count,
                      const double *samples, int64_t sample_count, double margin, double cell, double parallel,
                      int64_t *count) {
    *count = 0;
    if (!triangle_count) return 1;
    double low[3], high[3];
    for (int k = 0; k < 3; k++) {
        double least = points[k], most = points[k];
        for (int64_t i = 1; i < point_count; i++) {
            double v = points[3 * i + k];
            if (v < least) least = v;
            if (v > most) most = v;
        }
        low[k] = least - margin;
        high[k] = most + margin;
    }
    int boxes = 0;
    for (int64_t s = 0; s < sample_count; s++) {
        const double *sample = samples + 6 * s;
        int near = 1;
        for (int k = 0; k < 3; k++) near = near && low[k] <= sample[k] && sample[k] <= high[k];
        if (!near) continue;
        int64_t here[3];
        for (int k = 0; k < 3; k++) {
            double v = sample[k] / cell;
            if (!hf_finite(v) || !hf_floor(v, &here[k])) return 0;
        }
        if (!boxes) {           /* the triangles' boxes, once there is a sample near the mesh */
            for (int64_t n = 0; n < triangle_count; n++) {
                triangle *t = &triangles[n];
                const double *a = points + 3 * t->a, *b = points + 3 * t->b, *c = points + 3 * t->c;
                for (int k = 0; k < 3; k++) {
                    double least = a[k], most = a[k];
                    if (b[k] < least) least = b[k];
                    if (c[k] < least) least = c[k];
                    if (b[k] > most) most = b[k];
                    if (c[k] > most) most = c[k];
                    double lo = (least - margin) / cell, hi = (most + margin) / cell;
                    if (!hf_finite(lo) || !hf_finite(hi) || !hf_floor(lo, &t->low[k]) || !hf_floor(hi, &t->high[k]))
                        return 0;
                }
                unit_normal(a, b, c, t);
            }
            boxes = 1;
        }
        for (int64_t n = 0; n < triangle_count; n++) {
            const triangle *t = &triangles[n];
            if (here[0] < t->low[0] || here[0] > t->high[0] || here[1] < t->low[1] || here[1] > t->high[1]
                || here[2] < t->low[2] || here[2] > t->high[2] || !t->has_normal) continue;
            double q[3];
            if (!closest(sample, points + 3 * t->a, points + 3 * t->b, points + 3 * t->c, q)) return 0;
            double dx = sample[0] - q[0], dy = sample[1] - q[1], dz = sample[2] - q[2];
            if (hf_sqrt(dx * dx + dy * dy + dz * dz) < margin
                && hf_fabs(t->normal[0] * sample[3] + t->normal[1] * sample[4] + t->normal[2] * sample[5]) >= parallel) {
                *count += 1;
                break;
            }
        }
    }
    return 1;
}

/* Per mesh of `data` (those with a nonzero byte in `only`, all without it): how many of `samples` (sample_count x 6
   doubles: point, unit normal) lie on its surface (felyne_face.coplanar_counts before it drops the zeros). */
HF_EXPORT int hf_coplanar_counts(const uint8_t *data, int64_t size, const uint8_t *only, int64_t only_size,
                                 const double *samples, int64_t sample_count, double margin, double cell,
                                 double parallel, const uint32_t *formats, int64_t format_count, int64_t bone_size,
                                 int64_t *counts, int64_t count_size) {
    mod_file mod;
    if (!hf_finite(margin) || !hf_finite(cell) || !hf_finite(parallel) || !mod_open(&mod, data, size)
        || count_size != mod.mesh_count || (only && only_size != mod.mesh_count)) return HF_REFUSED;
    int64_t at = mod.bones + bone_size * mod.bone_count + 48;
    int64_t inverse = mod.bones + (bone_size + MATRIX_SIZE) * mod.bone_count;
    if (!hf_inside(size, at, 12) || !hf_inside(size, inverse, 4) || !hf_inside(size, inverse + 48, 12))
        return HF_REFUSED;
    double scale = f32_at(data + inverse), offset[3];
    for (int k = 0; k < 3; k++) offset[k] = f32_at(data + at + 4 * k) + f32_at(data + inverse + 48 + 4 * k);
    double *points = malloc(sizeof(double) * 3 * 65536);
    int64_t *strip = NULL;
    triangle *triangles = NULL;
    int status = points ? HF_DONE : HF_REFUSED;
    for (int64_t mesh = 0; status == HF_DONE && mesh < mod.mesh_count; mesh++) {
        mesh_record m;
        counts[mesh] = 0;
        int wanted = !only || only[mesh];
        if (!mesh_at(&mod, mesh, wanted, &m)) { status = HF_REFUSED; break; }
        if (!wanted) continue;
        if (!format_known(m.fmt, formats, format_count) || !read_positions(&mod, &m, points)) {
            status = HF_REFUSED;
            break;
        }
        for (int64_t k = 0; k < 3 * m.count; k++) {
            points[k] = points[k] * scale + offset[k % 3];
            if (!hf_finite(points[k])) status = HF_REFUSED;
        }
        free(strip);
        free(triangles);
        strip = status == HF_DONE ? read_strip(&mod, &m) : NULL;
        triangles = strip ? malloc(sizeof(triangle) * (size_t)(m.length ? m.length : 1)) : NULL;
        if (!strip || !triangles) { status = HF_REFUSED; break; }
        int64_t triangle_count = 0;
        for (int64_t i = 0; i + 2 < m.length; i++) {
            int64_t a = strip[i], b = strip[i + 1], c = strip[i + 2];
            if (a == b || b == c || a == c || a < 0 || b < 0 || c < 0 || a >= m.count || b >= m.count
                || c >= m.count) continue;
            triangle *t = &triangles[triangle_count++];
            t->a = a;
            t->b = i % 2 == 0 ? b : c;
            t->c = i % 2 == 0 ? c : b;
        }
        if (!samples_on(points, m.count, triangles, triangle_count, samples, sample_count, margin, cell, parallel,
                        &counts[mesh])) status = HF_REFUSED;
    }
    free(points);
    free(strip);
    free(triangles);
    return status;
}

/* ----- sinking ---------------------------------------------------------------------------------------------------- */

typedef struct {
    int64_t key[3];
    int64_t vertex;     /* the first vertex with this key, -1 for an empty slot */
} weld_slot;

static uint64_t weld_hash(const int64_t *key) {
    uint64_t h = 1469598103934665603ULL;
    for (int k = 0; k < 3; k++) { h ^= (uint64_t)key[k]; h *= 1099511628211ULL; h ^= h >> 29; }
    return h;
}

/* felyne_face.sunk_positions over `positions` (count x 3, overwritten): `strip` indices, `depth` in the model's
   unit, `weld` the distance under which vertices are one point. 0 when Python would raise. */
static int sunk_positions(double *positions, int64_t count, const int64_t *strip, int64_t length, double depth,
                          double weld) {
    if (!count) return 1;
    int64_t capacity = 1;
    while (capacity < 2 * count) capacity <<= 1;
    weld_slot *slots = malloc(sizeof(weld_slot) * capacity);
    int64_t *ids = malloc(sizeof(int64_t) * count);         /* each vertex's weld: its slot */
    double *totals = calloc((size_t)capacity * 3, sizeof(double));
    unsigned char *touched = calloc((size_t)capacity, 1);   /* the weld is in some triangle (setdefault) */
    int ok = slots && ids && totals && touched;
    for (int64_t s = 0; ok && s < capacity; s++) slots[s].vertex = -1;
    for (int64_t v = 0; ok && v < count; v++) {
        int64_t key[3];
        for (int k = 0; k < 3; k++) {
            double scaled = positions[3 * v + k] / weld;
            if (!hf_finite(scaled) || !hf_round(scaled, &key[k])) ok = 0;
        }
        if (!ok) break;
        uint64_t s = weld_hash(key) & (uint64_t)(capacity - 1);
        while (slots[s].vertex >= 0 && !(slots[s].key[0] == key[0] && slots[s].key[1] == key[1]
                                         && slots[s].key[2] == key[2])) s = (s + 1) & (uint64_t)(capacity - 1);
        if (slots[s].vertex < 0) {
            slots[s].vertex = v;
            for (int k = 0; k < 3; k++) slots[s].key[k] = key[k];
        }
        ids[v] = (int64_t)s;
    }
    for (int64_t i = 0; ok && i + 2 < length; i++) {
        int64_t a = strip[i], b = strip[i + 1], c = strip[i + 2];
        if (a == b || b == c || a == c) continue;
        if (i % 2) { int64_t swap = b; b = c; c = swap; }
        const double *pa = positions + 3 * a, *pb = positions + 3 * b, *pc = positions + 3 * c;
        double ux = pb[0] - pa[0], uy = pb[1] - pa[1], uz = pb[2] - pa[2];
        double vx = pc[0] - pa[0], vy = pc[1] - pa[1], vz = pc[2] - pa[2];
        double face[3] = {uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx};
        int64_t corners[3] = {a, b, c};
        for (int corner = 0; corner < 3; corner++) {
            int64_t s = ids[corners[corner]];
            touched[s] = 1;
            for (int k = 0; k < 3; k++) totals[3 * s + k] += face[k];
        }
    }
    for (int64_t v = 0; ok && v < count; v++) {
        int64_t s = ids[v];
        if (!touched[s]) continue;
        const double *n = totals + 3 * s;
        double length_ = hf_sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]);
        if (length_ == 0) continue;
        if (!hf_finite(length_)) { ok = 0; break; }
        for (int k = 0; k < 3; k++) positions[3 * v + k] = positions[3 * v + k] - depth * n[k] / length_;
    }
    free(slots);
    free(ids);
    free(totals);
    free(touched);
    return ok;
}

static int f32_fits(double x, uint32_t *bits) {
    union { uint32_t u; float f; } v;
    v.f = (float)x;
    if (!hf_finite((double)v.f)) return 0;      /* Python refuses a float too large for the f format */
    *bits = v.u;
    return 1;
}

/* felyne_face.sink_meshes: `out` (a copy of `data`) with the vertices of `meshes` (ascending, as Python sorts them)
   sunk `depth` skeleton units behind their front. */
HF_EXPORT int hf_sink_meshes(const uint8_t *data, int64_t size, uint8_t *out, const int64_t *meshes,
                             int64_t mesh_list_count, double depth, double weld, const uint32_t *formats,
                             int64_t format_count, int64_t bone_size) {
    mod_file mod;
    if (!hf_finite(depth) || !hf_finite(weld) || !mod_open(&mod, data, size)) return HF_REFUSED;
    int64_t inverse = mod.bones + (bone_size + MATRIX_SIZE) * mod.bone_count;
    if (!hf_inside(size, inverse, 4)) return HF_REFUSED;
    double scale = f32_at(data + inverse);
    if (!(scale > 0)) return HF_REFUSED;
    double model_depth = depth / scale;
    if (!hf_finite(model_depth)) return HF_REFUSED;
    double *positions = malloc(sizeof(double) * 3 * 65536);
    int64_t *strip = NULL;
    int status = positions ? HF_DONE : HF_REFUSED;
    for (int64_t i = 0; status == HF_DONE && i < mesh_list_count; i++) {
        int64_t mesh = meshes[i];
        mesh_record m;
        if (mesh < 0 || mesh >= mod.mesh_count || !mesh_at(&mod, mesh, 1, &m)
            || !format_known(m.fmt, formats, format_count)) { status = HF_REFUSED; break; }
        free(strip);
        strip = read_strip(&mod, &m);
        if (!strip) { status = HF_REFUSED; break; }
        for (int64_t k = 0; k < m.length; k++)
            if (strip[k] < 0 || strip[k] >= m.count) status = HF_REFUSED;
        if (status != HF_DONE || !read_positions(&mod, &m, positions)
            || !sunk_positions(positions, m.count, strip, m.length, model_depth, weld)) { status = HF_REFUSED; break; }
        int64_t start = mod.vertices + m.buffer + m.stride * m.base;
        for (int64_t k = 0; status == HF_DONE && k < m.count; k++) {
            uint32_t bits[3];
            for (int axis = 0; axis < 3; axis++)
                if (!f32_fits(positions[3 * k + axis], &bits[axis])) status = HF_REFUSED;
            if (status != HF_DONE) break;
            for (int axis = 0; axis < 3; axis++) hf_put32(out + start + m.stride * k + 4 * axis, bits[axis]);
        }
    }
    free(positions);
    free(strip);
    return status;
}
