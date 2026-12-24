/* What the loader checks before it uses the library (core/native/__init__.py): the ABI version and the hash of the
   sources the library was built from (tools/build/build_native.py passes it as HF_SOURCE_HASH). The hash is also
   embedded as plain text after "HFNATIVE-SRC:", so a test can read it from the file without loading it. */

#include "heavenfall_native.h"

#ifndef HF_SOURCE_HASH
#define HF_SOURCE_HASH "unknown"
#endif

static const char SOURCE[] = "HFNATIVE-SRC:" HF_SOURCE_HASH;

HF_EXPORT int hf_abi(void) { return HF_ABI; }

HF_EXPORT const char *hf_source(void) { return SOURCE + 13; }
