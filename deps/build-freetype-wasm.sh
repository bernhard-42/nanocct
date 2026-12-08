#!/bin/bash
# Build FreeType 2.14.3 as a static PIC library for Emscripten/Pyodide into deps/freetype-wasm.
# Counterpart of deps/build-freetype-{macos,manylinux,windows}.sh, with identical flags and unmodified sources.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"$HERE/fetch-freetype-src.sh"
source "$HERE/wasm-env.sh"

cmake -S "$HERE/freetype-src" -B "$HERE/freetype-build-wasm" -G Ninja \
  -D CMAKE_TOOLCHAIN_FILE="$PYODIDE_CMAKE_TOOLCHAIN" \
  -D CMAKE_BUILD_TYPE=Release \
  -D CMAKE_INSTALL_PREFIX="$HERE/freetype-wasm" \
  -D CMAKE_INSTALL_LIBDIR=lib \
  -D CMAKE_POSITION_INDEPENDENT_CODE=ON \
  -D BUILD_SHARED_LIBS=OFF \
  -D FT_DISABLE_ZLIB=TRUE \
  -D FT_DISABLE_BZIP2=TRUE \
  -D FT_DISABLE_PNG=TRUE \
  -D FT_DISABLE_HARFBUZZ=TRUE \
  -D FT_DISABLE_BROTLI=TRUE

ninja -C "$HERE/freetype-build-wasm" ${NINJA_JOBS:+-j $NINJA_JOBS} install
test -f "$HERE/freetype-wasm/lib/libfreetype.a"
echo "FreeType installed to $HERE/freetype-wasm"
