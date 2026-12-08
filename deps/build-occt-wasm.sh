#!/bin/bash
# Build unmodified OCCT 8.0.2 as shared Emscripten SIDE_MODULEs into deps/occt-wasm.
# Counterpart of deps/build-occt-{macos,manylinux,windows}.sh.
#
# Usage: deps/build-occt-wasm.sh [install-prefix]   (default: deps/occt-wasm)
# Set NANOCCT_OCCT_SPIKE=1 to build only the 7 spike toolkits (TKernel, TKMath, TKG2d, TKG3d,
# TKGeomBase, TKService, TKOpenGles) for fast local bring-up on low-RAM/disk machines.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PREFIX="${1:-$HERE/occt-wasm}"
BUILD="$HERE/occt-build-wasm"

"$HERE/fetch-occt-src.sh"
[ -d "$HERE/rapidjson/include/rapidjson" ] || { echo "missing $HERE/rapidjson (run 'make rapidjson')" >&2; exit 1; }
[ -f "$HERE/freetype-wasm/lib/libfreetype.a" ] || { echo "missing $HERE/freetype-wasm (run 'make PLATFORM=wasm freetype')" >&2; exit 1; }

FREEIMAGE_LIB="$HERE/freeimage-wasm/lib/libFreeImage.so"
if [ ! -f "$FREEIMAGE_LIB" ]; then
  FREEIMAGE_LIB="$HERE/freeimage-wasm/lib/libfreeimage.so"
fi
[ -f "$FREEIMAGE_LIB" ] || { echo "missing $HERE/freeimage-wasm (run 'make PLATFORM=wasm freeimage')" >&2; exit 1; }

source "$HERE/wasm-env.sh"

MODULE_FLAGS=()
if [ "${NANOCCT_OCCT_SPIKE:-0}" = "1" ]; then
  MODULE_FLAGS=(
    -D BUILD_MODULE_FoundationClasses=ON
    -D BUILD_MODULE_ModelingData=OFF
    -D BUILD_MODULE_ModelingAlgorithms=OFF
    -D BUILD_MODULE_ApplicationFramework=OFF
    -D BUILD_MODULE_DataExchange=OFF
    -D BUILD_MODULE_Visualization=OFF
    -D "BUILD_ADDITIONAL_TOOLKITS=TKG2d;TKG3d;TKGeomBase;TKService;TKOpenGles"
  )
fi

cmake -S "$HERE/occt-src" -B "$BUILD" -G Ninja \
  -D CMAKE_TOOLCHAIN_FILE="$PYODIDE_CMAKE_TOOLCHAIN" \
  -D CMAKE_PROJECT_INCLUDE="$HERE/occt-wasm.cmake" \
  -D CMAKE_BUILD_TYPE=Release \
  -D BUILD_LIBRARY_TYPE=Shared \
  -D BUILD_SOVERSION_NUMBERS=0 \
  -D BUILD_OPT_PROFILE=Default \
  -D INSTALL_DIR="$PREFIX" \
  -D "CMAKE_FIND_ROOT_PATH=$HERE/freetype-wasm;$HERE/freeimage-wasm;$HERE/rapidjson" \
  -D CMAKE_FIND_ROOT_PATH_MODE_LIBRARY=BOTH \
  -D CMAKE_FIND_ROOT_PATH_MODE_INCLUDE=BOTH \
  -D 3RDPARTY_FREETYPE_DIR="$HERE/freetype-wasm" \
  -D 3RDPARTY_FREETYPE_LIBRARY="$HERE/freetype-wasm/lib/libfreetype.a" \
  -D 3RDPARTY_FREETYPE_LIBRARY_DIR="$HERE/freetype-wasm/lib" \
  -D 3RDPARTY_FREETYPE_INCLUDE_DIR_ft2build="$HERE/freetype-wasm/include/freetype2" \
  -D 3RDPARTY_FREETYPE_INCLUDE_DIR_freetype2="$HERE/freetype-wasm/include/freetype2" \
  -D 3RDPARTY_FREEIMAGE_DIR="$HERE/freeimage-wasm" \
  -D 3RDPARTY_FREEIMAGE_LIBRARY="$FREEIMAGE_LIB" \
  -D 3RDPARTY_FREEIMAGE_LIBRARY_DIR="$HERE/freeimage-wasm/lib" \
  -D 3RDPARTY_FREEIMAGE_LIBRARY_freeimage="$FREEIMAGE_LIB" \
  -D 3RDPARTY_FREEIMAGE_LIBRARY_DIR_freeimage="$HERE/freeimage-wasm/lib" \
  -D 3RDPARTY_FREEIMAGE_INCLUDE_DIR="$HERE/freeimage-wasm/include" \
  -D 3RDPARTY_RAPIDJSON_DIR="$HERE/rapidjson" \
  -D USE_VTK=OFF \
  -D USE_TBB=OFF \
  -D USE_TK=OFF \
  -D USE_FFMPEG=OFF \
  -D USE_XLIB=OFF \
  -D USE_FREETYPE=ON \
  -D USE_FREEIMAGE=ON \
  -D USE_RAPIDJSON=ON \
  -D BUILD_CPP_STANDARD=C++17 \
  -D BUILD_RELEASE_DISABLE_EXCEPTIONS=OFF \
  -D BUILD_MODULE_Draw=OFF \
  -D BUILD_GTEST=OFF \
  "${MODULE_FLAGS[@]}"

ninja -C "$BUILD" ${NINJA_JOBS:+-j $NINJA_JOBS} install

# Partial 7-toolkit spike does not build TKV3d, so Font_BRepFont.hxx and Font_BRepTextBuilder.hxx
# (deprecated typedefs to StdPrs_*) would dangle; neutralise only the installed copies during spike builds.
if [ "${NANOCCT_OCCT_SPIKE:-0}" = "1" ] && [ ! -f "$PREFIX/include/opencascade/StdPrs_BRepFont.hxx" ]; then
  for _hdr in Font_BRepFont.hxx Font_BRepTextBuilder.hxx; do
    if [ -f "$PREFIX/include/opencascade/$_hdr" ]; then
      printf '#pragma once\n' > "$PREFIX/include/opencascade/$_hdr"
    fi
  done
fi

# Hide statically linked FreeType symbols (FT_*, FTC_*, TT_*) from any OCCT toolkit that pulls in libfreetype.a
# (libTKService.so, libTKOpenGles.so). wasm-ld does not support --version-script or --exclude-libs, so re-link
# affected toolkits with -sSIDE_MODULE=2 and -sEXPORTED_FUNCTIONS=@<file> listing every non-FreeType symbol.
PYTHONPATH="$ROOT" "$WASM_VENV/bin/python" - "$BUILD" "$PREFIX/lib" <<'PY'
import shutil, subprocess, sys
from pathlib import Path
from generator.symbols import _wasm_defined_symbols

build = Path(sys.argv[1])
install_lib = Path(sys.argv[2])
runtime_prefixes = ("__wasm_", "__start_em_", "__stop_em_")

for so in sorted(install_lib.glob("libTK*.so")):
    tk = so.stem.removeprefix("lib")
    exps = _wasm_defined_symbols(so)
    ft = sorted(s for s in exps if s.startswith(("FT_", "FTC_", "TT_")))
    if not ft:
        continue
    runtime_hooks = {s for s in exps if s.startswith(runtime_prefixes)}
    keep = sorted(s for s in exps if not s.startswith(("FT_", "FTC_", "TT_") + runtime_prefixes))
    rsp = build / f"{tk}_exports.txt"
    rsp.write_text("\n".join(f"_{s}" for s in keep) + "\n")
    out = subprocess.check_output(
        ["ninja", "-C", str(build), "-t", "commands", f"lin32/clang/lib/lib{tk}.so"], text=True
    )
    raw = [line for line in out.splitlines() if line.strip()][-1]
    cmd = " && ".join(p.strip() for p in raw.split("&&") if p.strip() != ":")
    cmd = cmd.replace("-s SIDE_MODULE=1", "-sSIDE_MODULE=2").replace("-sSIDE_MODULE=1", "-sSIDE_MODULE=2")
    cmd = f"{cmd} -sEXPORTED_FUNCTIONS=@{rsp.resolve()}"
    subprocess.run(cmd, shell=True, cwd=str(build), check=True)
    relinked = build / "lin32" / "clang" / "lib" / f"lib{tk}.so"
    shutil.copy2(relinked, so)
    new_exps = _wasm_defined_symbols(so)
    new_ft = [s for s in new_exps if s.startswith(("FT_", "FTC_", "TT_"))]
    missing_keep = sorted(set(keep) - new_exps)
    missing_hooks = sorted(runtime_hooks - new_exps)
    print(f"{tk}: {len(exps)} -> {len(new_exps)} exports, FT leaks: {len(ft)} -> {len(new_ft)}, "
          f"size={so.stat().st_size / 1024 / 1024:.2f} MB")
    assert not [s for s in new_ft if s != "TT_RunIns"], f"{tk} still leaks FreeType symbols: {new_ft[:5]}"
    assert not missing_keep, f"{tk} lost OCCT exports: {missing_keep[:5]}"
    assert not missing_hooks, f"{tk} missing runtime hooks: {missing_hooks}"
PY
echo "OCCT installed to $PREFIX"
