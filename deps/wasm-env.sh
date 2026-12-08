#!/bin/bash
# Environment setup for building nanocct for PyEmscripten (PEP 776 / PEP 783).
# Source this file from deps/build-*-wasm.sh and Makefile recipes:
#
#   source deps/wasm-env.sh
#
# PYODIDE_XBUILDENV_VERSION is the one place that pins the Pyodide cross-build environment (mirroring TAG in
# deps/fetch-occt-src.sh): 314.0.8 targets CPython 3.14.2, Emscripten 5.0.3 and pyemscripten_2026_0_wasm32.
# No conda/micromamba is used; uv manages .venv-wasm and pyodide xbuildenv manages the sysroot and emsdk.

_NANOCCT_WASM_HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_NANOCCT_WASM_ROOT="$(cd "$_NANOCCT_WASM_HERE/.." && pwd)"

export PYODIDE_XBUILDENV_VERSION="${PYODIDE_XBUILDENV_VERSION:-314.0.8}"
export WASM_VENV="$_NANOCCT_WASM_ROOT/.venv-wasm"
export PYODIDE_XBUILDENV_PATH="$_NANOCCT_WASM_ROOT/deps/xbuildenv"

case ":$PATH:" in
  *":$WASM_VENV/bin:"*) ;;
  *) export PATH="$WASM_VENV/bin:$PATH" ;;
esac

if [ "${NANOCCT_WASM_ENV_ONLY:-0}" = "1" ]; then
  return 0 2>/dev/null || exit 0
fi

if ! command -v pyodide >/dev/null 2>&1; then
  echo "wasm-env.sh: pyodide not found in $WASM_VENV/bin -- run 'make PLATFORM=wasm env' first" >&2
  return 1 2>/dev/null || exit 1
fi

_emsdk_dir="$(pyodide config get emsdk_dir 2>/dev/null || true)"
if [ -z "$_emsdk_dir" ] || [ ! -f "$_emsdk_dir/emsdk_env.sh" ]; then
  _emsdk_dir="$(find "$PYODIDE_XBUILDENV_PATH" -maxdepth 4 -name emsdk_env.sh -printf '%h\n' 2>/dev/null | head -n 1 || true)"
fi
if [ -z "$_emsdk_dir" ] || [ ! -f "$_emsdk_dir/emsdk_env.sh" ]; then
  echo "wasm-env.sh: emsdk_env.sh not found under $PYODIDE_XBUILDENV_PATH -- run 'make PLATFORM=wasm env' first" >&2
  return 1 2>/dev/null || exit 1
fi

EMSDK_QUIET=1 source "$_emsdk_dir/emsdk_env.sh" >/dev/null

if ! command -v emcc >/dev/null 2>&1; then
  echo "wasm-env.sh: emcc not on PATH after sourcing $_emsdk_dir/emsdk_env.sh" >&2
  return 1 2>/dev/null || exit 1
fi
if ! command -v node >/dev/null 2>&1; then
  echo "wasm-env.sh: node not on PATH after sourcing $_emsdk_dir/emsdk_env.sh" >&2
  return 1 2>/dev/null || exit 1
fi

export PYODIDE_CMAKE_TOOLCHAIN="$(pyodide config get cmake_toolchain_file)"
export PYODIDE_PYTHON_INCLUDE="$(pyodide config get python_include_dir)"
export PYEMSCRIPTEN_PLATFORM_VERSION="$(pyodide config get pyemscripten_platform_version 2>/dev/null || pyodide config get pyodide_abi_version)"
export SIDE_MODULE_CFLAGS="$(pyodide config get cflags)"
export SIDE_MODULE_CXXFLAGS="$(pyodide config get cxxflags)"
export SIDE_MODULE_LDFLAGS="$(pyodide config get ldflags)"
export EMSCRIPTEN_SYSROOT="$(emcc --cflags | tr ' ' '\n' | sed -n 's/^--sysroot=//p' | head -n 1)"
_em_llvm_root="$(em-config LLVM_ROOT)"
export EMSDK_CLANG_RESOURCE_DIR="$("$_em_llvm_root/clang" -print-resource-dir)"
export NANOCCT_WASM_CLANG_ARGS="--target=wasm32-unknown-emscripten --sysroot=${EMSCRIPTEN_SYSROOT} -DEMSCRIPTEN -DHAVE_GLES2 -DHAVE_GLES2_EXT -isystem ${EMSCRIPTEN_SYSROOT}/include/c++/v1 -isystem ${EMSCRIPTEN_SYSROOT}/include/compat -isystem ${EMSCRIPTEN_SYSROOT}/include -include ${_NANOCCT_WASM_HERE}/wasm-libclang-compat.h"
