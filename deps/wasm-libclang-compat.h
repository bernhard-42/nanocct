/* Parse-only compatibility shim for pip libclang 18.1.1 reading Emscripten 5.0.3's LLVM 23 libc++ headers.
 * Passed solely via -include in NANOCCT_WASM_CLANG_ARGS during `make PLATFORM=wasm generate`; never used by
 * em++ when compiling OCCT or the extension modules. */
#pragma once
#if defined(__clang__) && __clang_major__ < 19
#  define __builtin_ctzg(x, ...) 0
#  define __builtin_clzg(x, ...) 0
#  define __builtin_popcountg(x) 0
#endif
