/* malloc for the song kernel's WebAssembly module (tools/build/build_song_wasm.py), in place of the C library's: that
   one rounds a large block up to a power of two, and a song's blocks are tens of megabytes on a phone's browser. The
   kernel takes a few blocks at a time, so a list of them read from the start is enough: the first free one large
   enough, cut to what is asked. Memory only grows, by what is missing after a last free block. */

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ALIGN 16
#define WASM_PAGE 65536

typedef struct {
    size_t size;            /* of the bytes after this header, a multiple of ALIGN */
    size_t free;
    size_t unused[2];       /* the header is ALIGN bytes long */
} block;

extern unsigned char __heap_base;
static uintptr_t first, end;        /* the blocks lie one after the other in [first, end) */

static block *after(block *b) { return (block *)((char *)(b + 1) + b->size); }

/* Leave `size` bytes in `b` and make the rest a free block, when there is room for one. */
static void cut(block *b, size_t size) {
    if (b->size < size + sizeof(block) + ALIGN) return;
    size_t rest = b->size - size - sizeof(block);
    b->size = size;
    block *next = after(b);
    next->size = rest;
    next->free = 1;
}

static int grow(uintptr_t to) {
    size_t have = (size_t)__builtin_wasm_memory_size(0) * WASM_PAGE;
    if (to <= have) return 1;
    return __builtin_wasm_memory_grow(0, (to - have + WASM_PAGE - 1) / WASM_PAGE) != (size_t)-1;
}

void *malloc(size_t asked) {
    if (asked > PTRDIFF_MAX - 2 * ALIGN) return 0;
    size_t size = (asked + (asked == 0) + ALIGN - 1) / ALIGN * ALIGN;
    if (!first) first = end = ((uintptr_t)&__heap_base + ALIGN - 1) / ALIGN * ALIGN;
    block *last = 0;
    for (block *b = (block *)first; (uintptr_t)b < end; b = after(b)) {
        while (b->free && (uintptr_t)after(b) < end && after(b)->free) b->size += sizeof(block) + after(b)->size;
        if (b->free && b->size >= size) {
            b->free = 0;
            cut(b, size);
            return b + 1;
        }
        last = b;
    }
    block *b = last && last->free ? last : (block *)end;
    uintptr_t to = (uintptr_t)(b + 1);
    if (size > UINTPTR_MAX - WASM_PAGE - to || !grow(to + size)) return 0;
    b->size = size;
    b->free = 0;
    end = to + size;
    return b + 1;
}

void free(void *p) {
    if (p) ((block *)p - 1)->free = 1;
}

void *calloc(size_t count, size_t each) {
    if (each && count > PTRDIFF_MAX / each) return 0;
    void *p = malloc(count * each);
    if (p) memset(p, 0, count * each);
    return p;
}

void *realloc(void *p, size_t asked) {
    if (!p) return malloc(asked);
    block *b = (block *)p - 1;
    if (asked && asked <= b->size) {
        cut(b, (asked + ALIGN - 1) / ALIGN * ALIGN);
        return p;
    }
    void *moved = malloc(asked);
    if (!moved) return 0;
    memcpy(moved, p, b->size < asked ? b->size : asked);
    free(p);
    return moved;
}
