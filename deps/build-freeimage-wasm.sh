#!/bin/bash
# Build unmodified FreeImage 3.19.15 as a shared Emscripten SIDE_MODULE into deps/freeimage-wasm.
# Counterpart of deps/build-freeimage-{macos,manylinux,windows}.sh: shared so FreeImage_SO_Initialise()
# (__attribute__((constructor))) registers format plugins automatically on dlopen, with hidden visibility
# so bundled codecs (libpng, zlib, libjpeg, libtiff, OpenJPEG) cannot leak into the flat Wasm dylink namespace.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"$HERE/fetch-freeimage-src.sh"
source "$HERE/wasm-env.sh"

cmake -S "$HERE/freeimage-src" -B "$HERE/freeimage-build-wasm" -G Ninja \
  -D CMAKE_TOOLCHAIN_FILE="$PYODIDE_CMAKE_TOOLCHAIN" \
  -D CMAKE_PROJECT_INCLUDE="$HERE/freeimage-wasm.cmake" \
  -D CMAKE_BUILD_TYPE=Release \
  -D CMAKE_INSTALL_PREFIX="$HERE/freeimage-wasm" \
  -D CMAKE_INSTALL_LIBDIR=lib \
  -D CMAKE_POSITION_INDEPENDENT_CODE=ON \
  -D FREEIMAGE_STATIC=OFF \
  -D BUILD_SHARED_LIBS=ON \
  -D BUILD_TESTS=OFF \
  -D BUILD_WEBP=OFF \
  -D BUILD_OPENEXR=OFF \
  -D BUILD_LIBRAWLITE=OFF \
  -D BUILD_JXR=OFF \
  -D CMAKE_C_VISIBILITY_PRESET=hidden \
  -D CMAKE_CXX_VISIBILITY_PRESET=hidden \
  -D CMAKE_VISIBILITY_INLINES_HIDDEN=ON

ninja -C "$HERE/freeimage-build-wasm" ${NINJA_JOBS:+-j $NINJA_JOBS} install

LIB="$HERE/freeimage-wasm/lib/libFreeImage.so"
if [ ! -f "$LIB" ]; then
  LIB="$HERE/freeimage-wasm/lib/libfreeimage.so"
fi
test -f "$LIB"

# Assert only FreeImage_* (plus Wasm/Emscripten runtime hooks) are exported.
"$WASM_VENV/bin/python" - "$LIB" <<'EOF'
import re, sys
from pathlib import Path
from auditwheel_emscripten import get_exports

lib = Path(sys.argv[1])
exports = next(iter(get_exports(lib).values()))
names = [s.name for s in exports]
fi = [n for n in names if n.startswith("FreeImage_")]
runtime = re.compile(r"^(__wasm_call_ctors|__wasm_apply_data_relocs|__post_instantiate|__stack_pointer|__memory_base|__table_base|memory|__indirect_function_table|__data_end|__global_base|__heap_base|__dso_handle|__start_em_asm|__stop_em_asm|__start_em_js|__stop_em_js|__start_em_lib_deps|__stop_em_lib_deps|_emscripten_.*)$")
leaked = [n for n in names if not n.startswith("FreeImage_") and not runtime.match(n)]
print(f"FreeImage ({lib.name}): {len(fi)} FreeImage_* exports, {len(names) - len(fi) - len(leaked)} runtime exports, {len(leaked)} other")
if len(leaked) > 0:
    print("FreeImage exports non-FreeImage symbols:", file=sys.stderr)
    for n in leaked[:30]:
        print(f"  {n}", file=sys.stderr)
    sys.exit(1)
if len(fi) < 200:
    print(f"Expected >= 200 FreeImage_* exports, got {len(fi)}", file=sys.stderr)
    sys.exit(1)
EOF
echo "FreeImage installed to $HERE/freeimage-wasm"
