/* Export on the console (export.h): core/save/export.py and core/save/move_in.py over HfSaveIo. */
#include "export.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hf_save_files.h"

#if defined(__has_include)
#if __has_include("heav.h")
#define HF_EXPORT_HAS_CORE 1
#include "heav.h"
#endif
#endif

#define USER_SIZE HF_FILE_USER1_SIZE
#define CARD_SIZE HF_FILE_CARD1_SIZE
#define IDENTITY_SIZE 8u
#define USER_IDENTITY_AT 0x12794u          /* extras.py USER_IDENTITY_AT (MH4U's; the console has no MH4G) */
#define CARD_IDENTITY_AT 0x10u             /* extras.py CARD_IDENTITY_AT */
#define PLAY_TIME_AT 0x40u                 /* extras.py PLAY_TIME_AT: the plain user file's play time */
#define CHEAT_FLAG "hfcheat"               /* launcher.h HF_CHEAT_FLAG_NAME: the cheats' switch moves with the save */
#define RECORD_MAGIC "HFE1"
#define RECORD_MAX 2048u
/* the move: three slots' user, card, sidecars, Layered Sets, Quest Pool and Shiny Dex files */
#define MAX_EXPORT (HF_SAVE_SLOTS * (2 + 2 * HF_BRING_PAIRS + HF_EXPORT_SIDES))
/* the record's line: a letter, a name of 7 (every file an export writes), a flag, a size of 6 digits, a hash */
typedef char record_holds_every_file[MAX_EXPORT * 40 + 64 <= RECORD_MAX ? 1 : -1];
#define MOVE_MAX 48                        /* the move's record: the oldest lines are forgotten past this */

enum { IN_SAVE = 's', IN_EXTDATA = 'e' };

static uint32_t rd32(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

/* bring.c's hash of what a Bring writes: FNV-1a over 64 bits */
static uint64_t fnv64(const uint8_t *p, uint32_t n) {
    uint64_t h = 0xCBF29CE484222325ull;
    while (n--) h = (h ^ *p++) * 0x100000001B3ull;
    return h;
}

static void copy_name(char out[HF_BRING_NAME], const char *name) { snprintf(out, HF_BRING_NAME, "%.*s", HF_BRING_NAME - 1, name); }

void hf_export_side_name(int slot, int k, char out[HF_BRING_NAME]) {
    if (k < 2) hf_bring_user_extras(slot, k, out);
    else if (k < 4) hf_bring_card_extras(slot, k - 2, out);
    else if (k == 4) hf_bring_heav_extras(slot, out);
    else snprintf(out, HF_BRING_NAME, HF_SIDECAR_KEPT_EXTRAS_FMT, slot);
}

void hf_export_free(HfExported *out) {
    int k;
    if (!out) return;
    free(out->user);
    free(out->card);
    for (k = 0; k < HF_EXPORT_SIDES; k++) free(out->side[k].bytes);
    memset(out, 0, sizeof *out);
}

static int present(const HfExportSide *s) { return s->bytes != NULL && s->size != 0; }

#ifdef HF_EXPORT_HAS_CORE

static int extras_code(int code) {
    if (code == HF_EXTRAS_E_FULL) return HF_EXPORT_E_FULL;
    return code == HF_EXTRAS_E_SIZE ? HF_EXPORT_E_CORRUPT : HF_EXPORT_E_ARG;
}

/* One kind's image split from `work` (the file, cleaned in place); `image` zeroed first. */
static int split(uint32_t kind, uint8_t *work, int slot, uint8_t *image, uint32_t generation,
                 const uint8_t *sets, struct hf_links *links) {
    uint32_t image_size = kind == HF_EXTRAS_USER ? HF_EXTRAS_USER_IMAGE_SIZE : HF_EXTRAS_CARD_IMAGE_SIZE;
    int code;
    memset(image, 0, image_size);
    code = kind == HF_EXTRAS_USER
               ? hf_clean_split(work, (uint32_t)slot, NULL, image, generation, USER_IDENTITY_AT, sets, links, NULL)
               : hf_extras_split_card(work, CARD_SIZE, (uint32_t)slot, NULL, 0, image, image_size, generation);
    return code < 0 ? extras_code(code) : 0;
}

/* One kind's images after the export (export.py _images): the hunter's new image in file `a` (the generation after
 * the newest of this hunter's; the same bytes when the export is made again), file `b` gone; another hunter's images
 * named in `foreign` for hfkeepN. A file with nothing to set apart has no image: both files go. `work` becomes the
 * file as MH4U knows it (extras.clean). */
static int kind_images(uint32_t kind, uint8_t *work, int slot, const HfExportSide *in, HfExportSide *out,
                       const uint8_t *foreign[4], int *foreigns, uint8_t *sets) {
    struct hf_links links = {0};
    int base = kind == HF_EXTRAS_USER ? 0 : 2, g, mine[2] = {0, 0}, has, rc;
    uint32_t size = kind == HF_EXTRAS_USER ? USER_SIZE : CARD_SIZE, newest = 0;
    uint32_t image_size = kind == HF_EXTRAS_USER ? HF_EXTRAS_USER_IMAGE_SIZE : HF_EXTRAS_CARD_IMAGE_SIZE;
    uint8_t identity[IDENTITY_SIZE], *image, *before;
    memcpy(identity, work + (kind == HF_EXTRAS_USER ? USER_IDENTITY_AT : CARD_IDENTITY_AT), IDENTITY_SIZE);
    for (g = 0; g < 2; g++) {
        const HfExportSide *s = &in[base + g];
        int valid = present(s) && (s->size == image_size || (kind == HF_EXTRAS_USER && s->size == 0x6000)) && hf_extras_image_kind(s->bytes, s->size) == (int)kind;
        if (s->bytes && !valid) return HF_EXPORT_E_CORRUPT;
        mine[g] = valid && hf_extras_owned_by(s->bytes, identity, (uint32_t)slot) == 1;
        if (valid && !mine[g]) foreign[(*foreigns)++] = s->bytes;
        if (mine[g] && hf_extras_generation(s->bytes) > newest) newest = hf_extras_generation(s->bytes);
    }
    has = kind == HF_EXTRAS_USER ? hf_extras_user_has(work, size) : hf_extras_card_has(work, size);
    if (!(image = (uint8_t *)malloc(image_size))) return HF_EXPORT_E_MEMORY;
    if (!(before = (uint8_t *)malloc(size))) {
        free(image);
        return HF_EXPORT_E_MEMORY;
    }
    memcpy(before, work, size);
    rc = split(kind, work, slot, image, newest, sets, &links);   /* the file cleaned either way (extras.clean) */
    if (!rc && kind == HF_EXTRAS_USER && !has) {
        has = (sets && links.count) || memcmp(work,before,HF_SELECTOR) || memcmp(work+HF_SELECTOR+28,before+HF_SELECTOR+28,
                                                       USER_SIZE-HF_SELECTOR-28);
        if (!has) memcpy(work,before,USER_SIZE);
    }
    if (!rc && !has) {
        for (g = 0; g < 2; g++)
            if (present(&in[base + g])) out[base + g].change = HF_EXPORT_DELETE;
        free(image);
        image = NULL;
    } else if (!rc && !(mine[0] && in[base].size >= image_size && !memcmp(in[base].bytes, image, image_size))) {
        if (newest == 0xFFFFFFFFu) rc = HF_EXPORT_E_FULL;
        else {
            memcpy(work, before, size);
            rc = split(kind, work, slot, image, newest + 1, sets, &links);
        }
    }
    free(before);
    if (rc) {
        free(image);
        return rc;
    }
    if (image) {
        if (sets) hf_clean_links(sets, &links, 0);
        out[base].change = HF_EXPORT_WRITE;
        out[base].bytes = image;
        out[base].size = image_size;
        if (present(&in[base + 1])) out[base + 1].change = HF_EXPORT_DELETE;
    }
    return 0;
}

/* The newest of the images (the first on a tie, as Python's max). */
static const uint8_t *newest_of(const uint8_t *const *images, int n) {
    const uint8_t *best = NULL;
    int i;
    for (i = 0; i < n; i++)
        if (!best || hf_extras_generation(images[i]) > hf_extras_generation(best)) best = images[i];
    return best;
}

/* hfkeepN holding the newest image of another hunter of each kind (export.py _kept). */
static int kept_file(const HfExportSide *in, const uint8_t *users[], int nu, const uint8_t *cards[], int nc,
                     HfExportSide *out) {
    uint8_t *kept;
    if (!nu && !nc) return 0;
    if (!(kept = (uint8_t *)calloc(1, HF_SIDECAR_KEPT_EXTRAS_SIZE))) return HF_EXPORT_E_MEMORY;
    if (present(in))
        memcpy(kept, in->bytes, in->size < HF_SIDECAR_KEPT_EXTRAS_SIZE ? in->size : HF_SIDECAR_KEPT_EXTRAS_SIZE);
    if (in->size == 0xb000) {
        memmove(kept + HF_SIDECAR_USER_EXTRAS_SIZE, kept + 0x6000, HF_SIDECAR_CARD_EXTRAS_SIZE);
        memset(kept + 0x6000, 0, HF_SIDECAR_USER_EXTRAS_SIZE - 0x6000);
    }
    for (int k=0;k<2;k++) {
        const uint8_t *next;
        uint8_t *old=kept+(k ? HF_SIDECAR_USER_EXTRAS_SIZE : 0);
        uint32_t size=k ? HF_SIDECAR_CARD_EXTRAS_SIZE : HF_SIDECAR_USER_EXTRAS_SIZE;
        if (!(k ? nc : nu)) continue;
        next=k ? newest_of(cards,nc) : newest_of(users,nu);
        uint32_t used = !k && next[4] < 3 ? 0x6000 : size;
        if (!memcmp(old,next,used)) continue;
        for (uint32_t j=0;j<size;j++)
            if (old[j]) { free(kept); return HF_EXPORT_E_FULL; }
        memcpy(old,next,used);
    }
    out->change = HF_EXPORT_WRITE;
    out->bytes = kept;
    out->size = HF_SIDECAR_KEPT_EXTRAS_SIZE;
    return 0;
}

/* The slot's hfheavN after the export (export.py _heav): another hunter's blocks kept, this hunter's replaced by one
 * block per file. */
static int heav_file(const uint8_t *user, const uint8_t *card, int slot, const HfExportSide *in, HfExportSide *out) {
    uint8_t ids[2 * IDENTITY_SIZE], *heav;
    int valid = 0, k, code;
    if (!(heav = (uint8_t *)calloc(1, HF_HEAV_SIZE))) return HF_EXPORT_E_MEMORY;
    memcpy(ids, user + USER_IDENTITY_AT, IDENTITY_SIZE);
    if (card) memcpy(ids + IDENTITY_SIZE, card + CARD_IDENTITY_AT, IDENTITY_SIZE);
    if (present(in) && in->size == HF_HEAV_SIZE)
        valid = hf_heav_without(in->bytes, in->size, ids, card ? 2 : 1, (uint32_t)slot, heav) == 1;
    for (k = 0; k < 2; k++) {
        const uint8_t *file = k ? card : user;
        if (!file) continue;
        code = hf_heav_append(file, k ? CARD_SIZE : USER_SIZE, heav, HF_HEAV_SIZE, (uint32_t)slot);
        if (code == HF_EXTRAS_E_FULL) {
            free(heav);
            return HF_EXPORT_E_FULL;
        }
        if (code < 0) {
            free(heav);
            return HF_EXPORT_E_ARG;
        }
        if (code == HF_HEAV_APPENDED) valid = 1;
    }
    if (valid) {
        out->change = HF_EXPORT_WRITE;
        out->bytes = heav;
        out->size = HF_HEAV_SIZE;
        return 0;
    }
    free(heav);
    if (present(in)) out->change = HF_EXPORT_DELETE;
    return 0;
}

/* Bring's own join of what the export leaves in MH4U's slot gives the hunter back byte for byte (export.py
 * _check_comes_back): `user` / `card` the exported files plain, the sidecars as MH4U's extdata will hold them. */
static int comes_back(const uint8_t *user, const uint8_t *card, const uint8_t *user_plain, const uint8_t *card_plain,
                      int slot, const HfExportSide in[HF_EXPORT_SIDES], const HfExportSide out[HF_EXPORT_SIDES]) {
    uint8_t *u = (uint8_t *)malloc(USER_SIZE), *c = card ? (uint8_t *)malloc(CARD_SIZE) : NULL;
    uint8_t *images[4] = {NULL, NULL, NULL, NULL};
    uint32_t sizes[4] = {0, 0, 0, 0}, left = 0;
    const uint8_t *heav = NULL;
    uint32_t heav_size = 0;
    int k, any = 0, back = 0, bad = !u || (card && !c);
    for (k = 0; k < 5 && !bad; k++) {   /* the join's names: both images of both kinds, then hfheavN */
        const HfExportSide *s = out[k].change == HF_EXPORT_WRITE ? &out[k] : out[k].change ? NULL : &in[k];
        if (!s || !present(s)) continue;
        any = 1;
        if (k == 4) {
            heav = s->bytes;
            heav_size = s->size;
        } else if (!(images[k] = (uint8_t *)malloc(s->size))) {
            bad = 1;
        } else {
            memcpy(images[k], s->bytes, s->size);   /* the join rewrites an image: a copy */
            sizes[k] = s->size;
        }
    }
    if (!bad) {
        memcpy(u, user, USER_SIZE);
        if (c) memcpy(c, card, CARD_SIZE);
        if (any && hf_bring_join(u, USER_SIZE, c, c ? CARD_SIZE : 0, slot, images, sizes, images + 2, sizes + 2, heav,
                                 heav_size, &left, NULL))
            bad = 1;
        if (!bad) {
            if (hf_clean_mode(u+HF_SELECTOR,u+USER_IDENTITY_AT,slot)==3) memset(u+HF_SELECTOR,0,28);
            hf_bring_unmark(u, USER_SIZE);
            if (c) hf_bring_unmark(c, CARD_SIZE);
            back = left == 0 && !memcmp(u, user_plain, USER_SIZE) && (!c || !memcmp(c, card_plain, CARD_SIZE));
        }
    }
    for (k = 0; k < 4; k++) free(images[k]);
    free(u);
    free(c);
    return bad ? -1 : back;
}

int hf_export_files(const HfBlowfish *bf, const uint8_t *user, uint32_t user_size, const uint8_t *card,
                    uint32_t card_size, int slot, const HfExportSide in[HF_EXPORT_SIDES], HfExported *out) {
    uint8_t *user_plain = NULL, *card_plain = NULL, *user_work = NULL, *card_work = NULL;
    const uint8_t *users[4], *cards[4];
    uint32_t user_seed = 0, card_seed = 0;
    int k, nu = 0, nc = 0, rc = 0, whole = 0;
    if (!out) return HF_EXPORT_E_ARG;
    memset(out, 0, sizeof *out);
    if (!bf || !user || !in || slot < 1 || slot > HF_SAVE_SLOTS) return out->code = HF_EXPORT_E_ARG;
    for (k = 0; k < HF_EXPORT_SIDES; k++) hf_export_side_name(slot, k, out->side[k].name);
    if (user_size != USER_SIZE || (card && card_size != CARD_SIZE)) return out->code = HF_EXPORT_E_CORRUPT;
    user_plain = (uint8_t *)malloc(USER_SIZE);
    user_work = (uint8_t *)malloc(USER_SIZE);
    if (card) {
        card_plain = (uint8_t *)malloc(CARD_SIZE);
        card_work = (uint8_t *)malloc(CARD_SIZE);
    }
    if (!user_plain || !user_work || (card && (!card_plain || !card_work))) {
        rc = HF_EXPORT_E_MEMORY;
        goto done;
    }
    memcpy(user_plain, user, USER_SIZE);
    if (card) memcpy(card_plain, card, CARD_SIZE);
    if (hf_save_decrypt(bf, user_plain, USER_SIZE, 0, &user_seed) ||
        (card && hf_save_decrypt(bf, card_plain, CARD_SIZE, HF_SAVECRYPT_CARD_BLOWFISH_FROM, &card_seed))) {
        rc = HF_EXPORT_E_CORRUPT;
        goto done;
    }
    hf_clean_coil(user_plain);   /* An older Bring could leave MH4U waist 848 in the own save. */
    hf_heav_encode_palicos(user_plain);
    hf_bring_unmark(user_plain, USER_SIZE);   /* the whole mark, the card's "not joined" word */
    if (card) hf_bring_unmark(card_plain, CARD_SIZE);
    if ((rc = heav_file(user_plain, card_plain, slot, &in[4], &out->side[4]))) goto done;
    memcpy(user_work, user_plain, USER_SIZE);
    hf_heav_clean(user_work, USER_SIZE);
    if (card) {
        memcpy(card_work, card_plain, CARD_SIZE);
        hf_heav_clean(card_work, CARD_SIZE);
    }
    rc = kind_images(HF_EXTRAS_USER,user_work,slot,in,out->side,users,&nu,
                     card_work ? card_work+HF_EXTRAS_CARD_SETS_AT : NULL);
    if (rc == HF_EXPORT_E_FULL) {
        memcpy(user_work,user_plain,USER_SIZE);
        hf_heav_clean(user_work,USER_SIZE);
        memset(user_work+HF_SELECTOR,0,28);
        hf_clean_mark(user_work+HF_SELECTOR,3,user_work+USER_IDENTITY_AT,slot,0,NULL);
        whole = 1;
        nu=0;
        rc=0;
    }
    if (rc || (card && (rc = kind_images(HF_EXTRAS_CARD, card_work, slot, in, out->side, cards, &nc, NULL))))
        goto done;

    out->set_aside = nu + nc;
    if ((rc = kept_file(&in[5], users, nu, cards, nc, &out->side[5]))) goto done;
    /* Whole retains Beta's fields, never fields reserved for the full edition. */
    if ((whole ? hf_heav_has(user_work, USER_SIZE) != 0 : hf_heav_mh4u_clean(user_work, USER_SIZE) != 1) ||
        (card && hf_heav_mh4u_clean(card_work, CARD_SIZE) != 1)) {
        rc = HF_EXPORT_E_NOT_CLEAN;
        goto done;
    }
    if ((k = comes_back(user_work, card_work, user_plain, card_plain, slot, in, out->side)) != 1) {
        rc = k < 0 ? HF_EXPORT_E_MEMORY : HF_EXPORT_E_NOT_BACK;
        goto done;
    }
    hf_save_encrypt(bf, user_work, USER_SIZE, 0, user_seed & 0xFFFF);
    out->user = user_work;
    out->user_size = USER_SIZE;
    user_work = NULL;
    if (card) {
        hf_save_encrypt(bf, card_work, CARD_SIZE, HF_SAVECRYPT_CARD_BLOWFISH_FROM, card_seed & 0xFFFF);
        out->card = card_work;
        out->card_size = CARD_SIZE;
        card_work = NULL;
    }
done:
    free(user_plain);
    free(card_plain);
    free(user_work);
    free(card_work);
    if (rc) {
        hf_export_free(out);
        for (k = 0; k < HF_EXPORT_SIDES; k++) hf_export_side_name(slot, k, out->side[k].name);
    }
    return out->code = rc;
}

#else

int hf_export_files(const HfBlowfish *bf, const uint8_t *user, uint32_t user_size, const uint8_t *card,
                    uint32_t card_size, int slot, const HfExportSide in[HF_EXPORT_SIDES], HfExported *out) {
    (void)bf, (void)user, (void)user_size, (void)card, (void)card_size, (void)slot, (void)in;
    if (out) memset(out, 0, sizeof *out);
    return out ? (out->code = HF_EXPORT_E_NO_JOIN) : HF_EXPORT_E_NO_JOIN;
}

#endif

/* ---- the writes into MH4U's save --------------------------------------------------------------------------------- */

typedef struct {
    int container;                 /* HF_BRING_MH4U_SAVE or HF_BRING_MH4U_EXTDATA */
    char name[HF_BRING_NAME];
    uint8_t *bytes;                /* what it becomes; NULL: deleted */
    uint32_t size;
    int existed;                   /* MH4U held it before: it is in the backup set */
    uint32_t old_size;
    uint64_t old_hash;
} Change;

static void failed_on(HfExportResult *out, const char *name) { copy_name(out->failed, name); }

static int letter_of(int container) { return container == HF_BRING_MH4U_SAVE ? IN_SAVE : IN_EXTDATA; }

/* "HFE1\n<stamp>\n<console>\n" then "<s|e> <name> <existed> <size> <hash>\n" for each file (what the backup set holds
 * of it), then "END\n". Its length, 0 when it does not fit. */
static uint32_t record_text(const HfSaveIo *io, const Change *c, int n, char *out, size_t cap) {
    size_t at = (size_t)snprintf(out, cap, "%s\n%s\n%s\n", RECORD_MAGIC, io->stamp ? io->stamp : "",
                                 io->console ? io->console : "");
    int i;
    for (i = 0; i < n && at < cap; i++)
        at += (size_t)snprintf(out + at, cap - at, "%c %s %d %lu %016llx\n", letter_of(c[i].container), c[i].name,
                               c[i].existed, (unsigned long)c[i].old_size, (unsigned long long)c[i].old_hash);
    if (at < cap) at += (size_t)snprintf(out + at, cap - at, "END\n");
    return at < cap ? (uint32_t)at : 0;
}

typedef struct {
    char stamp[HF_BRING_STAMP];
    char console[8];
    int count;
    Change file[MAX_EXPORT];
} Record;

/* 1 a whole record, else 0. */
static int record_read(const HfSaveIo *io, Record *r) {
    uint8_t *raw = NULL;
    uint32_t size = 0;
    char *p, *line, *save;
    int state = 0, whole = 0;
    memset(r, 0, sizeof *r);
    if (hf_save_load(io, HF_BRING_STATE, HF_EXPORT_RECORD, &raw, &size) || size >= RECORD_MAX ||
        !(p = (char *)malloc(size + 1))) {
        free(raw);
        return 0;
    }
    memcpy(p, raw, size);
    p[size] = 0;
    free(raw);
    for (line = p; line && !whole; line = save) {
        save = strchr(line, '\n');
        if (save) *save++ = 0;
        if (state == 0) {
            if (strcmp(line, RECORD_MAGIC)) break;
            state = 1;
        } else if (state == 1) {
            if (strlen(line) != HF_BRING_STAMP - 1) break;
            memcpy(r->stamp, line, HF_BRING_STAMP);
            state = 2;
        } else if (state == 2) {
            if (strlen(line) >= sizeof r->console) break;
            snprintf(r->console, sizeof r->console, "%s", line);
            state = 3;
        } else if (!strcmp(line, "END")) {
            whole = r->count > 0;
        } else {
            char letter, name[HF_BRING_NAME];
            int existed;
            unsigned long sz;
            unsigned long long hash;
            Change *c;
            if (r->count >= MAX_EXPORT || sscanf(line, "%c %15s %d %lu %llx", &letter, name, &existed, &sz, &hash) != 5 ||
                (letter != IN_SAVE && letter != IN_EXTDATA) || (existed != 0 && existed != 1) ||
                !hf_export_writable(letter == IN_SAVE ? HF_BRING_MH4U_SAVE : HF_BRING_MH4U_EXTDATA, name))
                break;
            c = &r->file[r->count++];
            c->container = letter == IN_SAVE ? HF_BRING_MH4U_SAVE : HF_BRING_MH4U_EXTDATA;
            copy_name(c->name, name);
            c->existed = existed;
            c->old_size = (uint32_t)sz;
            c->old_hash = hash;
        }
    }
    free(p);
    return whole;
}

int hf_export_writable(int container, const char *name) {
    static const char *const in_save[] = {HF_FILE_USER1_NAME, HF_FILE_USER2_NAME, HF_FILE_USER3_NAME,
                                          HF_FILE_SYSTEM_NAME};
    static const char *const in_extdata[] = {HF_FILE_CARD1_NAME, HF_FILE_CARD2_NAME, HF_FILE_CARD3_NAME,
                                             HF_FILE_CARDBOX_NAME, HF_FILE_QUEST1_NAME, HF_FILE_QUEST2_NAME,
                                             HF_FILE_QUEST3_NAME, HF_FILE_QUEST4_NAME, HF_FILE_QUEST5_NAME,
                                             HF_FILE_OTOMO1_NAME};
    int i, slot, k;
    if (!name) return 0;
    if (container == HF_BRING_MH4U_SAVE) {
        for (i = 0; i < 4; i++)
            if (!strcmp(name, in_save[i])) return 1;
        return 0;
    }
    if (container != HF_BRING_MH4U_EXTDATA) return 0;
    for (i = 0; i < 10; i++)
        if (!strcmp(name, in_extdata[i])) return 1;
    {
        char shared[HF_BRING_NAME];
        hf_bring_heav_extras(0, shared);        /* what the inbox left behind */
        if (!strcmp(name, shared)) return 1;
    }
    for (slot = 1; slot <= HF_SAVE_SLOTS; slot++) {
        for (k = 0; k < HF_EXPORT_SIDES; k++) {
            char side[HF_BRING_NAME];
            hf_export_side_name(slot, k, side);
            if (!strcmp(name, side)) return 1;
        }
        for (k = 0; k < 2; k++) {   /* the slot's Layered Sets, Quest Pool and Shiny Dex files */
            char sets[HF_BRING_NAME];
            hf_bring_set_name(slot, k, sets);
            if (!strcmp(name, sets)) return 1;
            hf_bring_pool_name(slot, k, sets);
            if (!strcmp(name, sets)) return 1;
            hf_bring_dex_name(slot, k, sets);
            if (!strcmp(name, sets)) return 1;
        }
    }
    return 0;
}

/* `c`'s file holds what it should: `want` (NULL: absent). */
static int holds(const HfSaveIo *io, int container, const char *name, const uint8_t *want, uint32_t size) {
    uint8_t *now = NULL;
    uint32_t got = 0;
    int rc = hf_save_load(io, container, name, &now, &got), same;
    same = want ? rc == 0 && got == size && !memcmp(now, want, size) : rc == 1;
    free(now);
    return same;
}

/* The file `c` as the backup set holds it (`from`: HF_BRING_BACKUP or HF_BRING_RESTORE), checked against the record's
 * size and hash. 0, or 1 when it is missing or not what was kept. */
static int kept_copy(const HfSaveIo *io, int from, const Change *c, uint8_t **buf, uint32_t *size) {
    int rc = hf_save_load(io, from, c->name, buf, size);
    if (rc == 0 && *size == c->old_size && fnv64(*buf, *size) == c->old_hash) return 0;
    free(*buf);
    *buf = NULL;
    return 1;
}

/* Every file back as the backup set holds it (a file the export made deleted), MH4U's save archive committed, all
 * read back: 1 when everything is as it was. */
static int put_back(const HfSaveIo *io, const Change *c, int n) {
    int i, all = 1, save = 0;
    for (i = n - 1; i >= 0; i--) {
        uint8_t *old = NULL;
        uint32_t size = 0;
        if (c[i].container == HF_BRING_MH4U_SAVE) save = 1;
        if (c[i].existed ? kept_copy(io, HF_BRING_BACKUP, &c[i], &old, &size) ||
                               io->write(io->ctx, c[i].container, c[i].name, old, size)
                         : io->remove(io->ctx, c[i].container, c[i].name))
            all = 0;
        free(old);
    }
    if (save && io->commit && io->commit(io->ctx, HF_BRING_MH4U_SAVE)) all = 0;
    for (i = 0; i < n && all; i++) {
        uint8_t *old = NULL;
        uint32_t size = 0;
        all = c[i].existed ? !kept_copy(io, HF_BRING_BACKUP, &c[i], &old, &size) &&
                                 holds(io, c[i].container, c[i].name, old, size)
                           : holds(io, c[i].container, c[i].name, NULL, 0);
        free(old);
    }
    return all;
}

/* The changes into MH4U's save: every file they replace copied into the backup set first, the record written (when
 * `record`), the writes in order, MH4U's save archive committed, everything read back; a failure puts back what was
 * written. The changes' buffers are freed. */
static int apply(const HfSaveIo *io, Change *c, int n, int record, HfExportResult *out) {
    uint8_t *old_record = NULL;
    uint32_t old_record_size = 0;
    int i, rc = HF_EXPORT_OK, save = 0, written = 0, had_record = 0;
    for (i = 0; i < n && rc == HF_EXPORT_OK; i++) {
        uint8_t *old = NULL;
        uint32_t size = 0;
        int got = hf_save_load(io, c[i].container, c[i].name, &old, &size);
        if (c[i].container == HF_BRING_MH4U_SAVE) save = 1;
        if (got == 1) {
            c[i].existed = 0;
        } else if (got || io->write(io->ctx, HF_BRING_BACKUP, c[i].name, old, size)) {
            failed_on(out, c[i].name);
            rc = got == HF_BRING_E_MEMORY ? HF_EXPORT_E_MEMORY : HF_EXPORT_E_BACKUP;
        } else {
            c[i].existed = 1;
            c[i].old_size = size;
            c[i].old_hash = fnv64(old, size);
            out->backed_up++;
        }
        free(old);
    }
    if (rc == HF_EXPORT_OK && record) {   /* the restore's way in, before the first write */
        char text[RECORD_MAX];
        uint32_t len = record_text(io, c, n, text, sizeof text);
        had_record = hf_save_load(io, HF_BRING_STATE, HF_EXPORT_RECORD, &old_record, &old_record_size) == 0;
        if (!len || io->write(io->ctx, HF_BRING_STATE, HF_EXPORT_RECORD, (const uint8_t *)text, len)) {
            failed_on(out, HF_EXPORT_RECORD);
            rc = HF_EXPORT_E_BACKUP;
            if (had_record) io->write(io->ctx, HF_BRING_STATE, HF_EXPORT_RECORD, old_record, old_record_size);
            else io->remove(io->ctx, HF_BRING_STATE, HF_EXPORT_RECORD);
        }
    }
    for (i = 0; i < n && rc == HF_EXPORT_OK; i++, written++) {
        if (!(c[i].bytes ? io->write(io->ctx, c[i].container, c[i].name, c[i].bytes, c[i].size)
                         : io->remove(io->ctx, c[i].container, c[i].name)))
            continue;
        failed_on(out, c[i].name);
        rc = HF_EXPORT_E_WRITE;
        written++;   /* the one that failed may be half written: it goes back too */
        break;
    }
    if (rc == HF_EXPORT_OK && save && io->commit && io->commit(io->ctx, HF_BRING_MH4U_SAVE)) {
        failed_on(out, HF_FILE_USER1_NAME);
        rc = HF_EXPORT_E_WRITE;
    }
    for (i = 0; i < n && rc == HF_EXPORT_OK; i++)
        if (!holds(io, c[i].container, c[i].name, c[i].bytes, c[i].size)) {
            failed_on(out, c[i].name);
            rc = HF_EXPORT_E_WRITE;
        }
    if (rc == HF_EXPORT_E_WRITE) {
        out->rolled_back = put_back(io, c, written < n ? written : n);
        if (out->rolled_back && record) {   /* nothing changed: the record is the last good export's again */
            if (had_record) io->write(io->ctx, HF_BRING_STATE, HF_EXPORT_RECORD, old_record, old_record_size);
            else io->remove(io->ctx, HF_BRING_STATE, HF_EXPORT_RECORD);
        }
    } else if (rc == HF_EXPORT_OK) {
        out->written = n;
    }
    free(old_record);
    for (i = 0; i < n; i++) free(c[i].bytes);
    return out->code = rc;
}

static int fail(HfExportResult *out, int code) { return out->code = code; }

static void name_of(char out[HF_BRING_NAME], const char *base, int number) {
    snprintf(out, HF_BRING_NAME, "%s%d", base, number);
}

/* MH4U's side of `slot` against the hunter `mine` (its plain user file): 0 free, else taken with *other / *newer as
 * export.py mh4u_taken (a file that does not read: *other and *damaged). -1 when it could not be looked at. */
static int mh4u_taken(const HfSaveIo *io, const HfBlowfish *bf, int slot, const uint8_t *mine, int *other,
                      int *newer, int *damaged) {
    char name[HF_BRING_NAME];
    HfBringSide side;
    uint8_t *theirs = NULL;
    uint32_t size = 0;
    *other = *newer = *damaged = 0;
    if (hf_bring_side(io, bf, HF_BRING_MH4U_SAVE, slot, &side)) return -1;
    if (!side.present || (side.readable && !side.hunter)) return 0;
    if (!side.readable) {
        *other = *damaged = 1;
        return 1;
    }
    name_of(name, "user", slot);
    if (hf_save_load(io, HF_BRING_MH4U_SAVE, name, &theirs, &size) || size != USER_SIZE ||
        hf_save_decrypt(bf, theirs, size, 0, NULL)) {
        free(theirs);
        *other = *damaged = 1;
        return 1;
    }
    *other = memcmp(theirs + USER_IDENTITY_AT, mine + USER_IDENTITY_AT, IDENTITY_SIZE) != 0;
    *newer = rd32(theirs + PLAY_TIME_AT) > rd32(mine + PLAY_TIME_AT);
    free(theirs);
    return 1;
}

/* The slot's sidecars as MH4U's extdata holds them now (export.py slot_sidecars). 0, or HF_EXPORT_E_READ. */
static int read_sides(const HfSaveIo *io, int slot, HfExportSide in[HF_EXPORT_SIDES], HfExportResult *out) {
    int k, rc;
    memset(in, 0, sizeof(HfExportSide) * HF_EXPORT_SIDES);
    for (k = 0; k < HF_EXPORT_SIDES; k++) {
        hf_export_side_name(slot, k, in[k].name);
        rc = hf_save_load(io, HF_BRING_MH4U_EXTDATA, in[k].name, &in[k].bytes, &in[k].size);
        if (rc == 1) {
            /* The generic loader also skips empty files. Never overwrite a listed, torn bank. */
            uint32_t size;
            if (k >= 4 || io->size(io->ctx, HF_BRING_MH4U_EXTDATA, in[k].name, &size) == 1) continue;
        }
        if (rc) {
            failed_on(out, in[k].name);
            return rc == HF_BRING_E_MEMORY ? HF_EXPORT_E_MEMORY : HF_EXPORT_E_READ;
        }
    }
    return 0;
}

static void free_sides(HfExportSide in[HF_EXPORT_SIDES]) {
    int k;
    for (k = 0; k < HF_EXPORT_SIDES; k++) free(in[k].bytes);
}

/* The own hunter of `slot` exported, its changes added to `c` (card, sidecars, his Layered Sets, Quest Pool and Shiny Dex files,
 * then `userN`). 0, or HF_EXPORT_E_*. */
static int slot_changes(const HfSaveIo *io, const HfBlowfish *bf, int slot, Change *c, int *n, HfExportResult *out) {
    HfExportSide in[HF_EXPORT_SIDES];
    HfExported ex;
    HfBringSet sets[HF_BRING_SETS];
    char user_name[HF_BRING_NAME], card_name[HF_BRING_NAME];
    uint8_t *user = NULL, *card = NULL, identity[HF_BRING_IDENTITY];
    uint32_t user_size = 0, card_size = 0;
    int rc, k, count = 0;
    name_of(user_name, "user", slot);
    name_of(card_name, "card", slot);
    rc = hf_save_load(io, HF_BRING_HEAVENFALL, user_name, &user, &user_size);
    if (rc) {
        failed_on(out, user_name);
        return rc == 1 ? HF_EXPORT_E_NO_HUNTER : HF_EXPORT_E_READ;
    }
    rc = hf_save_load(io, HF_BRING_HEAVENFALL, card_name, &card, &card_size);
    if (rc > 1 || rc < 0) {
        free(user);
        failed_on(out, card_name);
        return HF_EXPORT_E_READ;
    }
    if ((rc = read_sides(io, slot, in, out))) {
        free(user);
        free(card);
        free_sides(in);
        return rc;
    }
    rc = hf_export_files(bf, user, user_size, card, card_size, slot, in, &ex);
    /* the hunter's Layered Sets, Quest Pool and Shiny Dex files go with him into MH4U's extdata (export.py set_changes) */
    if (!rc && !hf_bring_identity(bf, user, user_size, identity) &&
        hf_bring_set_changes(io, HF_BRING_HEAVENFALL, HF_BRING_MH4U_EXTDATA, slot, identity, sets, &count, out->failed)) {
        hf_export_free(&ex);
        rc = HF_EXPORT_E_READ;
    }
    free(user);
    free(card);
    free_sides(in);
    if (rc) return rc;
    out->set_aside += ex.set_aside;
    if (ex.card) {
        c[*n].container = HF_BRING_MH4U_EXTDATA;
        copy_name(c[*n].name, card_name);
        c[*n].bytes = ex.card;
        c[(*n)++].size = ex.card_size;
        ex.card = NULL;
    }
    for (k = 0; k < HF_EXPORT_SIDES; k++) {
        if (!ex.side[k].change) continue;
        c[*n].container = HF_BRING_MH4U_EXTDATA;
        copy_name(c[*n].name, ex.side[k].name);
        c[*n].bytes = ex.side[k].change == HF_EXPORT_WRITE ? ex.side[k].bytes : NULL;
        c[(*n)++].size = ex.side[k].size;
        ex.side[k].bytes = NULL;
    }
    for (k = 0; k < count; k++) {
        c[*n].container = HF_BRING_MH4U_EXTDATA;
        copy_name(c[*n].name, sets[k].name);
        c[*n].bytes = sets[k].remove ? NULL : sets[k].bytes;
        c[(*n)++].size = sets[k].size;
    }
    c[*n].container = HF_BRING_MH4U_SAVE;   /* the user file last: a cut before it leaves MH4U's hunter as it was */
    copy_name(c[*n].name, user_name);
    c[*n].bytes = ex.user;
    c[(*n)++].size = ex.user_size;
    ex.user = NULL;
    hf_export_free(&ex);
    return 0;
}

/* The own slot's hunter: its plain user file (a new buffer) when it holds one; else HF_EXPORT_E_*. */
static int own_hunter(const HfSaveIo *io, const HfBlowfish *bf, int slot, uint8_t **plain, HfExportResult *out) {
    char name[HF_BRING_NAME];
    HfBringSide side;
    uint32_t size = 0;
    *plain = NULL;
    if (hf_bring_side(io, bf, HF_BRING_HEAVENFALL, slot, &side)) return HF_EXPORT_E_READ;
    if (!side.present) return HF_EXPORT_E_NO_HUNTER;
    if (!side.readable) return HF_EXPORT_E_CORRUPT;
    if (!side.hunter) return HF_EXPORT_E_NO_HUNTER;
    name_of(name, "user", slot);
    if (hf_save_load(io, HF_BRING_HEAVENFALL, name, plain, &size) || size != USER_SIZE ||
        hf_save_decrypt(bf, *plain, size, 0, NULL)) {
        free(*plain);
        *plain = NULL;
        failed_on(out, name);
        return HF_EXPORT_E_CORRUPT;
    }
    return 0;
}

/* 1 when pieces of MH4U's hunter of `slot` wait in the files a Take would replace (bring.py pieces_wait). His card has no
 * say in it. Files that cannot be read: 0, another check says so. */
static int pieces_wait(const HfSaveIo *io, const HfBlowfish *bf, int slot, HfExportResult *out) {
    static uint8_t *const none[2] = {NULL, NULL};
    static const uint32_t no_size[2] = {0, 0};
    HfExportSide in[HF_EXPORT_SIDES];
    char name[HF_BRING_NAME];
    uint8_t *user = NULL;
    uint32_t size = 0, left = 0, waiting = 0;
    int rc = 0;
    name_of(name, "user", slot);
    if (!hf_save_load(io, HF_BRING_MH4U_SAVE, name, &user, &size)) {
        if (!read_sides(io, slot, in, out) && size == USER_SIZE && !hf_save_decrypt(bf, user, size, 0, NULL)) {
            uint8_t *const images[2] = {in[0].bytes, in[1].bytes};
            const uint32_t sizes[2] = {in[0].size, in[1].size};
            rc = hf_bring_join(user, size, NULL, 0, slot, images, sizes, none, no_size, in[4].bytes, in[4].size, &left,
                               &waiting);
        }
        free_sides(in);
    }
    free(user);
    return rc == HF_BRING_E_WAITING || (!rc && waiting);
}

int hf_export_slot(const HfSaveIo *io, const HfBlowfish *bf, int slot, unsigned flags, HfExportResult *out) {
    Change c[2 + HF_BRING_SETS + HF_EXPORT_SIDES];
    uint8_t *mine = NULL;
    int rc, n = 0, i, damaged;
    if (!out) return HF_EXPORT_E_ARG;
    memset(out, 0, sizeof *out);
    if (!io || !bf || slot < 1 || slot > HF_SAVE_SLOTS) return fail(out, HF_EXPORT_E_ARG);
    if (!io->has(io->ctx, HF_BRING_HEAVENFALL)) return fail(out, HF_EXPORT_E_NO_WORLD);
    if (!io->has(io->ctx, HF_BRING_MH4U_SAVE) || !io->has(io->ctx, HF_BRING_MH4U_EXTDATA))
        return fail(out, HF_EXPORT_E_NO_MH4U);
    if ((rc = own_hunter(io, bf, slot, &mine, out))) return fail(out, rc);
    rc = mh4u_taken(io, bf, slot, mine, &out->other, &out->newer, &damaged);
    free(mine);
    if (rc < 0) return fail(out, HF_EXPORT_E_READ);
    if (rc && !out->other && pieces_wait(io, bf, slot, out)) return fail(out, HF_EXPORT_E_WAITING);
    if (rc && !(flags & HF_EXPORT_REPLACE)) return fail(out, HF_EXPORT_E_TAKEN);
    memset(c, 0, sizeof c);
    if ((rc = slot_changes(io, bf, slot, c, &n, out))) {
        for (i = 0; i < n; i++) free(c[i].bytes);
        return fail(out, rc);
    }
    return apply(io, c, n, 1, out);
}

#ifdef HF_EXPORT_HAS_CORE
/* The StreetPass inbox as MH4U gets it (export.py _inbox): `box`, the own `cardbox`, without the Guild Quests MH4U
 * cannot play, and `*apart` the sidecar that keeps them (NULL: none was there). A file of another size, or one that does
 * not decrypt, goes as it is. 0, or HF_EXPORT_E_*. */
static int inbox(uint8_t *box, uint32_t size, uint8_t **apart) {
    HfBlowfish *bf;
    uint8_t *plain, *back;
    uint32_t seed = 0;
    int rc = 0, code;
    *apart = NULL;
    if (size != HF_FILE_CARDBOX_SIZE) return 0;
    bf = (HfBlowfish *)malloc(sizeof *bf);
    plain = (uint8_t *)malloc(size);
    back = (uint8_t *)malloc(size);
    if (!bf || !plain || !back || !(*apart = (uint8_t *)calloc(1, HF_HEAV_SIZE))) {
        rc = HF_EXPORT_E_MEMORY;
        goto done;
    }
    hf_blowfish_init(bf);
    memcpy(plain, box, size);
    if (hf_save_decrypt(bf, plain, size, 0, &seed) || hf_heav_has(plain, size) != 1) goto done;
    code = hf_heav_append(plain, size, *apart, HF_HEAV_SIZE, 0);
    if (code != HF_HEAV_APPENDED) {
        rc = code == HF_EXTRAS_E_FULL ? HF_EXPORT_E_FULL : HF_EXPORT_E_ARG;
        goto done;
    }
    memcpy(back, plain, size);
    hf_heav_clean(plain, size);
    if (hf_heav_mh4u_clean(plain, size) != 1) rc = HF_EXPORT_E_NOT_CLEAN;
    memcpy(box, plain, size);
    if (!rc && (hf_heav_join(plain, size, *apart, HF_HEAV_SIZE) != 0 || memcmp(plain, back, size)))
        rc = HF_EXPORT_E_NOT_BACK;
    hf_save_encrypt(bf, box, size, 0, seed & 0xFFFF);
    free(bf);
    free(plain);
    free(back);
    if (rc) {
        free(*apart);
        *apart = NULL;
    }
    return rc;
done:
    free(bf);
    free(plain);
    free(back);
    free(*apart);
    *apart = NULL;
    return rc;
}
#else
static int inbox(uint8_t *box, uint32_t size, uint8_t **apart) {
    (void)box, (void)size;
    *apart = NULL;
    return 0;
}
#endif

int hf_export_common(const HfSaveIo *io, HfExportResult *out) {
    static const char *const shared[] = {HF_FILE_CARDBOX_NAME, HF_FILE_QUEST1_NAME, HF_FILE_QUEST2_NAME,
                                         HF_FILE_QUEST3_NAME,  HF_FILE_QUEST4_NAME, HF_FILE_QUEST5_NAME,
                                         HF_FILE_OTOMO1_NAME,  HF_FILE_SYSTEM_NAME};
    Change c[9];
    uint8_t *apart = NULL;
    uint32_t apart_size = 0;
    int i, n = 0, rc = 0;
    if (!out) return HF_EXPORT_E_ARG;
    memset(out, 0, sizeof *out);
    if (!io) return fail(out, HF_EXPORT_E_ARG);
    if (!io->has(io->ctx, HF_BRING_HEAVENFALL)) return fail(out, HF_EXPORT_E_NO_WORLD);
    if (!io->has(io->ctx, HF_BRING_MH4U_SAVE) || !io->has(io->ctx, HF_BRING_MH4U_EXTDATA))
        return fail(out, HF_EXPORT_E_NO_MH4U);
    memset(c, 0, sizeof c);
    for (i = 0; i < 8 && !rc; i++) {   /* the extdata's first, `system` (the save archive) last, then the commit */
        rc = hf_save_load(io, HF_BRING_HEAVENFALL, shared[i], &c[n].bytes, &c[n].size);
        if (rc == 0) {
            c[n].container = i == 7 ? HF_BRING_MH4U_SAVE : HF_BRING_MH4U_EXTDATA;
            copy_name(c[n++].name, shared[i]);
            if (i == 0) {   /* the inbox: what MH4U cannot play stays behind, in the shared sidecar */
                char name[HF_BRING_NAME];
                if ((rc = inbox(c[0].bytes, c[0].size, &apart))) {
                    failed_on(out, shared[i]);
                    break;
                }
                hf_bring_heav_extras(0, name);
                if (apart || io->size(io->ctx, HF_BRING_MH4U_EXTDATA, name, &apart_size) == 0) {
                    c[n].container = HF_BRING_MH4U_EXTDATA;
                    copy_name(c[n].name, name);
                    c[n].bytes = apart;
                    c[n++].size = apart ? HF_SIDECAR_HEAV_SIZE : 0;
                }
            }
        } else if (rc == 1) {
            rc = 0;
        } else {
            failed_on(out, shared[i]);
            rc = rc == HF_BRING_E_MEMORY ? HF_EXPORT_E_MEMORY : HF_EXPORT_E_READ;
        }
    }
    if (rc || !n) {
        for (i = 0; i < n; i++) free(c[i].bytes);
        return fail(out, rc ? rc : HF_EXPORT_E_NOTHING);
    }
    return apply(io, c, n, 1, out);
}

int hf_export_record_stamp(const HfSaveIo *io, char stamp[HF_BRING_STAMP]) {
    Record *r;
    int found;
    stamp[0] = 0;
    if (!io || !(r = (Record *)malloc(sizeof *r))) return 0;
    found = record_read(io, r) && !strcmp(r->console, io->console ? io->console : "");
    if (found) memcpy(stamp, r->stamp, HF_BRING_STAMP);
    free(r);
    return found;
}

int hf_export_undo(const HfSaveIo *io, HfExportResult *out) {
    Record *r;
    Change c[MAX_EXPORT];
    int i, n = 0, rc = 0;
    if (!out) return HF_EXPORT_E_ARG;
    memset(out, 0, sizeof *out);
    if (!io) return fail(out, HF_EXPORT_E_ARG);
    if (!(r = (Record *)malloc(sizeof *r))) return fail(out, HF_EXPORT_E_MEMORY);
    if (!record_read(io, r) || strcmp(r->console, io->console ? io->console : "")) {
        free(r);
        return fail(out, HF_EXPORT_E_NOTHING);
    }
    if (!io->has(io->ctx, HF_BRING_MH4U_SAVE) || !io->has(io->ctx, HF_BRING_MH4U_EXTDATA)) {
        free(r);
        return fail(out, HF_EXPORT_E_NO_MH4U);
    }
    memset(c, 0, sizeof c);
    for (i = 0; i < r->count && !rc; i++) {   /* the set must still hold each file it had, as it was kept */
        c[n] = r->file[i];
        c[n].bytes = NULL;
        if (r->file[i].existed && kept_copy(io, HF_BRING_RESTORE, &r->file[i], &c[n].bytes, &c[n].size)) {
            failed_on(out, r->file[i].name);
            rc = HF_EXPORT_E_NOTHING;
        }
        n++;
    }
    free(r);
    if (rc) {
        for (i = 0; i < n; i++) free(c[i].bytes);
        return fail(out, rc);
    }
    if ((rc = apply(io, c, n, 0, out)) == HF_EXPORT_OK)
        io->remove(io->ctx, HF_BRING_STATE, HF_EXPORT_RECORD);   /* done: nothing left to put back */
    return rc;
}

/* ---- the move at Heavenfall Beta's update (move_in.py) ----------------------------------------------------------- */

typedef struct {
    char console[8];
    int slot;
    uint64_t hash;
} MoveLine;

typedef struct {
    MoveLine line[MOVE_MAX];
    int count;
} Moves;

static void moves_read(const HfSaveIo *io, Moves *m) {
    uint8_t *raw = NULL;
    uint32_t size = 0;
    char *p, *line, *save;
    memset(m, 0, sizeof *m);
    if (hf_save_load(io, HF_BRING_STATE, HF_MOVE_RECORD, &raw, &size) || size >= RECORD_MAX * 2 ||
        !(p = (char *)malloc(size + 1))) {
        free(raw);
        return;
    }
    memcpy(p, raw, size);
    p[size] = 0;
    free(raw);
    for (line = p; line && m->count < MOVE_MAX; line = save) {
        unsigned long long hash;
        int slot;
        char console[8];
        save = strchr(line, '\n');
        if (save) *save++ = 0;
        if (sscanf(line, "%7s %d %llx", console, &slot, &hash) != 3 || slot < 1 || slot > HF_SAVE_SLOTS) continue;
        memcpy(m->line[m->count].console, console, sizeof console);
        m->line[m->count].slot = slot;
        m->line[m->count++].hash = hash;
    }
    free(p);
}

static int moved_before(const HfSaveIo *io, const Moves *m, int slot, uint64_t hash) {
    int i;
    for (i = 0; i < m->count; i++)
        if (m->line[i].slot == slot && m->line[i].hash == hash &&
            !strcmp(m->line[i].console, io->console ? io->console : ""))
            return 1;
    return 0;
}

/* The earlier save's slots with a file (a hunter, or one that does not read), each file's hash; how many. */
static int earlier_files(const HfSaveIo *io, const HfBlowfish *bf, int found[HF_SAVE_SLOTS],
                         uint64_t hashes[HF_SAVE_SLOTS]) {
    int slot, count = 0;
    for (slot = 1; slot <= HF_SAVE_SLOTS; slot++) {
        HfBringSide side;
        char name[HF_BRING_NAME];
        uint8_t *raw = NULL;
        uint32_t size = 0;
        found[slot - 1] = 0;
        hashes[slot - 1] = 0;
        if (hf_bring_side(io, bf, HF_BRING_EARLIER, slot, &side) || !side.present || (side.readable && !side.hunter))
            continue;
        name_of(name, "user", slot);
        if (hf_save_load(io, HF_BRING_EARLIER, name, &raw, &size) == 0) hashes[slot - 1] = fnv64(raw, size);
        free(raw);
        found[slot - 1] = 1;
        count++;
    }
    return count;
}

int hf_move_due(const HfSaveIo *io, const HfBlowfish *bf) {
    Moves *m;
    int found[HF_SAVE_SLOTS], slot, due = 0;
    uint64_t hashes[HF_SAVE_SLOTS];
    if (!io || !bf || !io->has(io->ctx, HF_BRING_EARLIER) || !earlier_files(io, bf, found, hashes)) return 0;
    if (!(m = (Moves *)malloc(sizeof *m))) return 0;
    moves_read(io, m);
    for (slot = 1; slot <= HF_SAVE_SLOTS; slot++)
        if (found[slot - 1] && !moved_before(io, m, slot, hashes[slot - 1])) due = 1;
    free(m);
    return due;
}

/* The earlier save's files added to the record: not moved again. 0 done. */
static int moves_add(const HfSaveIo *io, const int found[HF_SAVE_SLOTS], const uint64_t hashes[HF_SAVE_SLOTS]) {
    Moves *m = (Moves *)malloc(sizeof *m);
    char text[MOVE_MAX * 40];
    size_t at = 0;
    int slot, i, bad;
    if (!m) return 1;
    moves_read(io, m);
    for (slot = 1; slot <= HF_SAVE_SLOTS; slot++) {
        MoveLine *l;
        if (!found[slot - 1] || moved_before(io, m, slot, hashes[slot - 1])) continue;
        if (m->count == MOVE_MAX) {
            memmove(m->line, m->line + 1, sizeof m->line[0] * (MOVE_MAX - 1));
            m->count--;
        }
        l = &m->line[m->count++];
        snprintf(l->console, sizeof l->console, "%s", io->console ? io->console : "");
        l->slot = slot;
        l->hash = hashes[slot - 1];
    }
    for (i = 0; i < m->count; i++)
        at += (size_t)snprintf(text + at, sizeof text - at, "%s %d %016llx\n", m->line[i].console, m->line[i].slot,
                               (unsigned long long)m->line[i].hash);
    bad = io->write(io->ctx, HF_BRING_STATE, HF_MOVE_RECORD, (const uint8_t *)text, (uint32_t)at);
    free(m);
    return bad;
}

int hf_move_bring(const HfSaveIo *io, const HfBlowfish *bf, HfMove *out) {
    static const char *const shared[] = {HF_FILE_CARDBOX_NAME, HF_FILE_QUEST1_NAME, HF_FILE_QUEST2_NAME,
                                         HF_FILE_QUEST3_NAME,  HF_FILE_QUEST4_NAME, HF_FILE_QUEST5_NAME,
                                         HF_FILE_OTOMO1_NAME,  CHEAT_FLAG};
    HfBringChange changes[HF_BRING_MAX_CHANGES];
    HfBringResult r;
    uint64_t hashes[HF_SAVE_SLOTS], wrote[HF_BRING_MAX_CHANGES];
    uint32_t sizes[HF_BRING_MAX_CHANGES];
    char names[HF_BRING_MAX_CHANGES][HF_BRING_NAME];
    int found[HF_SAVE_SLOTS], removed[HF_BRING_MAX_CHANGES], slot, n = 0, i, rc = 0;
    if (!out) return HF_EXPORT_E_ARG;
    memset(out, 0, sizeof *out);
    if (!io || !bf) return out->code = HF_EXPORT_E_ARG;
    if (!hf_move_due(io, bf)) return 0;
    out->due = 1;
    if (!io->has(io->ctx, HF_BRING_HEAVENFALL)) return out->code = HF_EXPORT_E_NO_WORLD;
    earlier_files(io, bf, found, hashes);
    for (slot = 1; slot <= HF_SAVE_SLOTS; slot++) {   /* the own save must hold no hunter: its game never ran on it */
        HfBringSide side;
        if (hf_bring_side(io, bf, HF_BRING_HEAVENFALL, slot, &side)) return out->code = HF_EXPORT_E_READ;
        if (hf_bring_taken(&side)) out->taken = 1;
    }
    if (out->taken) {
        out->unrecorded = moves_add(io, found, hashes) != 0;
        return 0;
    }
    memset(changes, 0, sizeof changes);
    memset(&r, 0, sizeof r);
    for (slot = 1; slot <= HF_SAVE_SLOTS && !rc; slot++) {
        uint8_t *user, *card, identity[HF_BRING_IDENTITY];
        uint32_t user_size, card_size;
        HfBringSet sets[HF_BRING_SETS];
        int got, k, count = 0;
        if (!found[slot - 1]) continue;
        got = hf_bring_prepare(io, bf, HF_BRING_EARLIER, slot, &user, &user_size, &card, &card_size, &r);
        /* his Layered Sets, Quest Pool and Shiny Dex files, as Bring */
        if (!got && !hf_bring_identity(bf, user, user_size, identity) &&
            (got = hf_bring_set_changes(io, HF_BRING_MH4U_EXTDATA, HF_BRING_HEAVENFALL, slot, identity, sets, &count,
                                        r.failed))) {
            free(user);
            free(card);
        }
        if (got == HF_BRING_E_MEMORY || got == HF_BRING_E_READ) {
            rc = got == HF_BRING_E_MEMORY ? HF_EXPORT_E_MEMORY : HF_EXPORT_E_READ;   /* tried again next time */
            copy_name(out->failed, r.failed);
            break;
        }
        if (got) {
            out->kept[slot - 1] = HF_MOVE_NOT_BROUGHT;
            r.failed[0] = 0;
            continue;
        }
        if (card) {   /* the card first, as hf_bring_slot */
            name_of(changes[n].name, "card", slot);
            changes[n].bytes = card;
            changes[n++].size = card_size;
        }
        for (k = 0; k < count; k++) {   /* then the sets, as hf_bring_slot */
            copy_name(changes[n].name, sets[k].name);
            changes[n].bytes = sets[k].bytes;
            changes[n].size = sets[k].size;
            changes[n++].remove = sets[k].remove;
        }
        name_of(changes[n].name, "user", slot);
        changes[n].bytes = user;
        changes[n++].size = user_size;
        out->slot[slot - 1] = HF_MOVE_BROUGHT;
        if (r.left_over) out->kept[slot - 1] = HF_MOVE_KEPT_LEFT_OVER;
        r.left_over = 0;
    }
    if (!rc && !n) {   /* no hunter came: nothing is made (move_in.py), and the earlier save is not tried again */
        out->unrecorded = moves_add(io, found, hashes) != 0;
        return 0;
    }
    if (!rc) {   /* the shared files: the earlier `system`, MH4U's own, the cheats' switch */
        rc = hf_save_load(io, HF_BRING_EARLIER, HF_FILE_SYSTEM_NAME, &changes[n].bytes, &changes[n].size);
        if (rc == 0) copy_name(changes[n++].name, HF_FILE_SYSTEM_NAME);
        if (rc == 1) rc = 0;
        for (i = 0; i < 8 && !rc; i++) {
            uint32_t size = 0;
            if (i == 7 && io->size(io->ctx, HF_BRING_HEAVENFALL, CHEAT_FLAG, &size) != 1) break;   /* set here since */
            rc = hf_save_load(io, HF_BRING_MH4U_EXTDATA, shared[i], &changes[n].bytes, &changes[n].size);
            if (rc == 0) copy_name(changes[n++].name, shared[i]);
            if (rc == 1) rc = 0;
            if (rc) copy_name(out->failed, shared[i]);
        }
        if (rc) rc = rc == HF_BRING_E_MEMORY ? HF_EXPORT_E_MEMORY : HF_EXPORT_E_READ;
    }
    if (rc) {
        for (i = 0; i < n; i++) free(changes[i].bytes);
        memset(out->slot, 0, sizeof out->slot);
        return out->code = rc;
    }
    for (i = 0; i < n; i++) {   /* what each file must hold after the Bring, read back below */
        wrote[i] = fnv64(changes[i].bytes, changes[i].size);
        sizes[i] = changes[i].size;
        removed[i] = changes[i].remove;
        copy_name(names[i], changes[i].name);
    }
    if (n && hf_bring_apply(io, changes, n, &r)) {   /* nothing moved: the earlier save is tried again next time */
        memset(out->slot, 0, sizeof out->slot);
        copy_name(out->failed, r.failed);
        out->rolled_back = r.rolled_back;
        return out->code = r.code == HF_BRING_E_WRITE ? HF_EXPORT_E_WRITE : HF_EXPORT_E_BACKUP;
    }
    for (i = 0; i < n; i++) {   /* read back (move_in.py _verify): a file not as brought is never exported */
        uint8_t *now = NULL;
        uint32_t size = 0;
        int got = hf_save_load(io, HF_BRING_HEAVENFALL, names[i], &now, &size);
        int same = removed[i] ? got == 1 : got == 0 && size == sizes[i] && fnv64(now, size) == wrote[i];
        free(now);
        if (!same) {
            copy_name(out->failed, names[i]);
            out->code = HF_EXPORT_E_WRITE;
            for (slot = 1; slot <= HF_SAVE_SLOTS; slot++)
                if (out->slot[slot - 1] && !out->kept[slot - 1]) out->kept[slot - 1] = HF_MOVE_KEPT_EXPORT;
            break;
        }
    }
    out->unrecorded = moves_add(io, found, hashes) != 0;   /* the move is made: a record that fails only risks a repeat */
    return out->code;
}

int hf_move_export(const HfSaveIo *io, const HfBlowfish *bf, HfMove *move) {
    Change c[MAX_EXPORT];
    HfExportResult r;
    int slot, n = 0, i, any = 0;
    if (!io || !bf || !move) return HF_EXPORT_E_ARG;
    if (!io->has(io->ctx, HF_BRING_MH4U_SAVE) || !io->has(io->ctx, HF_BRING_MH4U_EXTDATA)) {
        move->export_code = HF_EXPORT_E_NO_MH4U;
        return move->export_code;
    }
    memset(c, 0, sizeof c);
    memset(&r, 0, sizeof r);
    for (slot = 1; slot <= HF_SAVE_SLOTS; slot++) {
        uint8_t *mine = NULL;
        int other = 0, newer = 0, damaged = 0, taken, start = n;
        if (!(move->slot[slot - 1] & HF_MOVE_BROUGHT) || move->kept[slot - 1]) continue;
        if (own_hunter(io, bf, slot, &mine, &r)) {
            move->kept[slot - 1] = HF_MOVE_KEPT_EXPORT;
            continue;
        }
        taken = mh4u_taken(io, bf, slot, mine, &other, &newer, &damaged);
        free(mine);
        /* the player's MH4U hunter is never replaced without a question: only a free slot or the same hunter with
           less play time takes the export */
        if (taken < 0 || damaged) move->kept[slot - 1] = HF_MOVE_KEPT_DAMAGED;
        else if (other) move->kept[slot - 1] = HF_MOVE_KEPT_OTHER;
        else if (newer) move->kept[slot - 1] = HF_MOVE_KEPT_NEWER;
        if (move->kept[slot - 1]) continue;
        if (slot_changes(io, bf, slot, c, &n, &r)) {
            for (i = start; i < n; i++) free(c[i].bytes);
            n = start;
            move->kept[slot - 1] = HF_MOVE_KEPT_EXPORT;
            continue;
        }
        any = 1;
    }
    if (!any) return 0;
    if (apply(io, c, n, 1, &r)) {
        move->export_code = r.code;
        move->rolled_back = r.rolled_back;
        copy_name(move->failed, r.failed);
        return r.code;
    }
    for (slot = 1; slot <= HF_SAVE_SLOTS; slot++)
        if ((move->slot[slot - 1] & HF_MOVE_BROUGHT) && !move->kept[slot - 1]) move->slot[slot - 1] |= HF_MOVE_EXPORTED;
    return 0;
}
