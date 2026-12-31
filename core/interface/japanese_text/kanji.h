/* Included once by keyboard.c. The five hooks below are installed only without either donor.
 * The main thread asks for the count, then reads the matching strings by index. Keep this list
 * until the next count so paging and accepting a word see exactly the same ordering. */
#pragma GCC optimize("no-tree-loop-distribute-patterns")

extern int keyboard_word_count(u8 *engine);
extern int keyboard_word_text(u8 *engine, u16 *out, u32 index, u32 bytes);
extern int keyboard_word_select(u8 *engine, u32 index, int learn);
extern int file_stream_open(u32 *stream, const u16 *path, u32 mode);
extern int file_stream_read(u32 *stream, int *read, void *buffer, u32 size);
extern void file_stream_close(void *file);

#define QUERY 0x69600          /* UTF-16 passed to predict and predict_next, relative to their engine */
#define BUCKETS 4096
#define SEED 2166136261u
#define STEP 16777619u
#define MAGIC 0x4B310000u

static u32 hash_bytes(const u8 *bytes, u32 size)
{
    u32 h = SEED;
    while (size--)
        h = (h ^ *bytes++) * STEP;
    return h;
}

static int read_at(u32 *stream, u32 offset, void *buffer, u32 size)
{
    int got = 0;
    stream[1] = offset;                 /* nn::fs::FileStream: handle, u64 position, u64 size */
    stream[2] = 0;
    return file_stream_read(stream, &got, buffer, size) >= 0 && (u32)got == size;
}

/* Nonfatal FileStream calls, as for custom songs. A short read, wrong version or damaged page leaves
 * the ordinary conversion list alone. tools/build/build_kanji.py writes the directory and pages. */
static u32 read_page(u8 *page, u32 bucket)
{
    static const char path[] = "rom:/system/swkbd/kanji.bin";
    u16 name[sizeof(path)];
    u32 stream[6], slot[3], size = 0, i;
    for (i = 0; i < sizeof(path); i++)
        name[i] = path[i];
    for (i = 0; i < 6; i++)
        stream[i] = 0;
    if (file_stream_open(stream, name, 1) >= 0 && (stream[0] & ~1u)
            && read_at(stream, sizeof(slot) * bucket, slot, sizeof(slot)) && slot[0] == (MAGIC | bucket)
            && slot[1] >= BUCKETS * sizeof(slot) && slot[1] <= BUCKETS * (sizeof(slot) + PAGE_BYTES)
            && slot[2] >= 4 && slot[2] <= PAGE_BYTES && read_at(stream, slot[1], page, slot[2])) {
        u32 n = slot[2] - 4;
        const u8 *tail = page + n;
        u32 check = tail[0] | (u32)tail[1] << 8 | (u32)tail[2] << 16 | (u32)tail[3] << 24;
        if (hash_bytes(page, n) == check)
            size = n;
    }
    if (stream[0] & ~1u)
        file_stream_close((void *)(stream[0] & ~1u));
    return size;
}

static u32 lookup(struct japanese_keyboard_state *state, const u8 *key, u32 length)
{
    u8 *page = state->page;
    u32 bucket = hash_bytes(key, length) % BUCKETS;
    u32 pos = 0, i, j;
    if (bucket + 1 != state->bucket) {
        state->bucket = 0;
        state->bytes = read_page(page, bucket);
        if (!state->bytes)
            return 0;
        state->bucket = bucket + 1;
    }
    u32 size = state->bytes;
    while (pos + 2 <= size) {
        u32 bytes = page[pos++], words = page[pos++], match = bytes == length;
        if (!bytes || bytes > READING || !words || words > CHOICES || pos + bytes > size)
            return 0;
        if (match)
            for (i = 0; i < length; i++)
                if (page[pos + i] != key[i])
                    match = 0;
        pos += bytes;
        for (i = 0; i < words; i++) {
            if (pos == size)
                return 0;
            u32 chars = page[pos++];
            if (!chars || chars > WORD_LENGTH || pos + chars * 2 > size)
                return 0;
            if (match) {
                for (j = 0; j < chars; j++) {
                    u16 code = page[pos + j * 2] | (u16)page[pos + j * 2 + 1] << 8;
                    if (!(code == 0x3005 || (code >= 0x3041 && code <= 0x30FF) ||
                          (code >= 0x4E00 && code <= 0x9FFF)))
                        return 0;
                    state->choices[i][j] = code;
                }
                state->choices[i][chars] = 0;
            }
            pos += chars * 2;
        }
        if (match)
            return words;
    }
    return 0;
}

static u32 convert(struct japanese_keyboard_state *state, const u16 *reading)
{
    u8 key[READING];
    u32 n, equal = 1;
    for (n = 0; n < READING && reading[n]; n++) {
        u32 c = reading[n];
        if (c >= 0x30A1 && c <= 0x30F6)
            c -= 0x60;
        if ((c < 0x3041 || c > 0x3096) && c != 0x30FC)
            return 0;
        key[n] = c - 0x3000;
        if (key[n] != state->reading[n])
            equal = 0;
    }
    if (!n || reading[n])
        return 0;
    if (equal && n == state->length)
        return state->cached;
    if (held()) {
        state->pending = 1;
        return 0;
    }
    state->length = n;
    for (u32 i = 0; i < n; i++)
        state->reading[i] = key[i];
    state->cached = lookup(state, key, n);
    return state->cached;
}

USED int kanji_count(u8 *engine)
{
    struct japanese_keyboard_state *state = &japanese_keyboard_state;
    int count = keyboard_word_count(engine);
    state->pending = 0;
    if (state->on && state->menu == 1 && count >= 0 && letters_typing(0)) {
        u32 added = convert(state, (const u16 *)(engine + QUERY));
        if (added && count <= 300 - (int)added) {
            state->added = added;
            return count + added;
        }
    }
    state->added = 0;
    return count;
}

USED int kanji_text(u8 *engine, u16 *out, u32 index, u32 bytes)
{
    struct japanese_keyboard_state *state = &japanese_keyboard_state;
    if (index >= state->added)
        return keyboard_word_text(engine, out, index - state->added, bytes);
    const u16 *word = state->choices[index];
    for (u32 i = 0; i <= WORD_LENGTH && i < bytes / 2; i++) {
        out[i] = word[i];
        if (!word[i])
            return 1;
    }
    return 0;
}

USED int kanji_select(u8 *engine, u32 index, int learn)
{
    u32 added = japanese_keyboard_state.added;
    if (index < added)
        return 1;                 /* never teach the regional dictionary a foreign index */
    return keyboard_word_select(engine, index - added, learn);
}
