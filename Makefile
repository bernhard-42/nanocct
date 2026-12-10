# nanocct — one entry point for building it yourself, on macOS, Linux and Windows.
#
#   make deps        fetch and build RapidJSON, FreeType, FreeImage and OCCT from scratch (long: OCCT is ~4 min on an M5)
#   make wheels      generate -> compile -> stubs -> wheel -> delocate -> test  (nanocct's wheel, into dist/)
#   make generate compile stubs wheel delocate test     the same, step by step -- every step runs once: the wheel is packed
#                    from what compile and stubs built, and the tests run against the repaired wheel in a fresh venv
#
# Toolchain.md 4.1/4.2 describe what the dependencies are and why.
#
# PLATFORMS
#   macOS    builds natively with Apple clang, driven through `uv`.
#   Linux    goes through the manylinux_2_28 container only (deps/run-manylinux.sh), so there is one Linux
#            environment and it is the one CI uses. Nothing here builds against the host's toolchain.
#   Windows  runs under Git Bash and reaches MSVC by importing vcvars64 in a generated .bat — never PowerShell.
#            Start it from a real session: launched over ssh, cl.exe fails sporadically with 0xC0000142.
#
# Every step orchestrates its own parallelism (ninja -j, NANOCCT_JOBS = one worker per core), so the targets
# themselves are serial. NINJA_JOBS=N limits the compilers `make compile` runs at once (ninja's default is one per core
# plus two): a large binding translation unit takes ~1.5 GB, so a machine with little RAM per core needs it -- WSL with
# 15 GB on 24 cores hung with the default and builds with NINJA_JOBS=8 (2026-10-23).
.NOTPARALLEL:
.DEFAULT_GOAL := wheels

# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Set the root working folder and test dependencies
#
# Every clean target builds its paths from ROOT, so an empty or wrong ROOT would aim `rm -rf` at the filesystem
# root. Refuse to run instead of trusting the expansion -- including when ROOT is overridden on the command line.
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

ROOT    := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))

ifeq ($(strip $(ROOT)),)
  $(error ROOT is empty -- refusing to run: the clean targets would expand to /)
endif
ifeq ($(strip $(ROOT)),/)
  $(error ROOT is the filesystem root -- refusing to run)
endif
ifeq ($(wildcard $(ROOT)/Makefile),)
  $(error ROOT=$(ROOT) does not contain this Makefile -- refusing to run)
endif
ifeq ($(wildcard $(ROOT)/generator/__main__.py),)
  $(error ROOT=$(ROOT) is not the nanocct tree -- refusing to run)
endif

DEPS    := $(ROOT)/deps
UNAME_S := $(shell uname -s)

ifeq ($(UNAME_S),Darwin)
  HOST_PLATFORM := macos
else ifeq ($(UNAME_S),Linux)
  HOST_PLATFORM := linux
else ifneq (,$(filter MINGW% MSYS% CYGWIN%,$(UNAME_S)))
  HOST_PLATFORM := windows
else ifeq ($(UNAME_S),)
  # `uname` produced nothing: almost certainly cmd.exe or PowerShell. Everything here is POSIX -- uname, cygpath,
  # shell recipes -- and the Windows build reaches MSVC by importing vcvars64 from a generated .bat, which is a
  # Git Bash idiom. Run it from Git Bash.
  $(error run this from Git Bash -- `uname` is not available, so this looks like cmd.exe or PowerShell)
else
  $(error unsupported platform '$(UNAME_S)')
endif

PLATFORM ?= $(HOST_PLATFORM)
ifeq (,$(filter macos linux windows wasm,$(PLATFORM)))
  $(error unsupported PLATFORM '$(PLATFORM)' -- expected macos, linux, windows or wasm)
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Toolkits
#
# The 45 toolkits in scope, hand-sorted in dependency order (Design.md 2). The order is not cosmetic: instantiation
# ownership follows it, and a toolkit that aliases another's instantiation must be imported after it. Update the
# list when OCCT adds a toolkit -- an audit of TOOLKITS.cmake against the manifest is what once found TKDECascade
# missing.
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

TOOLKITS := TKernel TKMath TKG2d TKG3d TKGeomBase TKBRep TKGeomAlgo TKTopAlgo TKPrim TKShHealing TKBO TKBool \
            TKHLR TKHelix TKMesh TKFillet TKOffset TKFeat TKXMesh TKService TKV3d TKOpenGl TKMeshVS TKCDF \
            TKLCAF TKCAF TKVCAF TKBinL TKBin TKXmlL TKXml TKDE TKXSBase TKXCAF TKDEIGES TKDESTEP TKDESTL \
            TKRWMesh TKDEGLTF TKDEOBJ TKDEPLY TKDEVRML TKBinXCAF TKXmlXCAF TKDECascade
TOOLKITS_WASM := $(patsubst TKOpenGl,TKOpenGles,$(TOOLKITS))
ifeq ($(PLATFORM),wasm)
  TK_FLAGS := --toolkit $(TOOLKITS_WASM)
else
  TK_FLAGS := --toolkit $(TOOLKITS)
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Build variables
#
# The development interpreter, pinned so the three machines are the same one. It is NOT the wheel's floor: that
# is `requires-python = ">=3.12"` and `wheel.py-api = "cp312"`, which say what a *user* can install. Until
# 2026-09-24 nothing pinned this and the three had drifted apart -- macOS 3.14.7, Linux 3.12.13, Windows 3.12.12 --
# so the suite ran on a different Python depending on which box you were on. The 3.12 floor is exercised by a second
# test step in CI (`make test PY_VERSION=3.12`, the same wheel), not by whichever interpreter a machine happens to pick.
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

PY_VERSION := 3.14
CPTAG      := cp$(subst .,,$(PY_VERSION))

# Per-platform plumbing. CONTAINER runs a command inside the manylinux image with the repository at /work.
CONTAINER  := $(DEPS)/run-manylinux.sh
ML_PY      := /work/.venv-ml/bin/python
ML_SYSPY   := /opt/python/$(CPTAG)-$(CPTAG)/bin/python
# the wheel's platform tag follows the host, as the container image does (deps/run-manylinux.sh): x86_64 or aarch64
ML_PLAT    := manylinux_2_28_$(shell uname -m)
WIN_PY     := $(ROOT)/.venv/Scripts/python.exe
# `make test` installs the repaired wheel here, a venv of its own (Linux: /work/.venv-test-ml in the container)
TEST_VENV  := $(ROOT)/.venv-test
# RUN_SH starts a bash script. Empty on macOS and Linux, where the #! line does it. On Windows it is Git Bash by its full
# path: native GNU make (Chocolatey's, "Built for Windows32") turns `#!/bin/bash` into `bash <script>` and calls
# CreateProcess without a path (make 4.4.1, src/w32/subproc/sub_proc.c), and CreateProcess searches System32 before
# PATH (Microsoft's CreateProcess documentation) -- so wherever WSL is installed, C:\Windows\System32\bash.exe wins.
# The first GitHub Actions run (windows-2025, 2026-09-28) stopped in fetch-rapidjson.sh with "Windows Subsystem for
# Linux has no installed distributions"; gauss never saw it because it has no System32\bash.exe.
ifeq ($(PLATFORM),windows)
  GIT_BASH := $(shell cygpath -m /usr/bin/bash.exe)
  ifeq ($(strip $(GIT_BASH)),)
    $(error cannot locate Git Bash (cygpath -m /usr/bin/bash.exe returned nothing) -- run this from Git Bash)
  endif
  RUN_SH := "$(GIT_BASH)"
else
  RUN_SH :=
endif
PY         := $(ROOT)/.venv/bin/python
WASM_VENV  := $(ROOT)/.venv-wasm
WASM_PY    := $(WASM_VENV)/bin/python
WASM_TEST_VENV := $(ROOT)/.venv-pyodide-test
WASM_HOST_TEST_VENV := $(ROOT)/.venv-wasm-host-test
ifeq ($(PLATFORM),macos)
  BUILD_DIR := $(ROOT)/build/dev
  STAGE_DIR := $(ROOT)/stage-mac
else ifeq ($(PLATFORM),windows)
  BUILD_DIR := $(ROOT)/build-win
  STAGE_DIR := $(ROOT)/stage-win
else ifeq ($(PLATFORM),wasm)
  BUILD_DIR := $(ROOT)/build-wasm
  STAGE_DIR := $(ROOT)/stage-wasm
else
  BUILD_DIR := $(ROOT)/build-ml
  STAGE_DIR := $(ROOT)/stage-ml
endif

.PHONY: wheels env deps sources occt freetype freeimage rapidjson generate check-parallel compile stubs wheel delocate test \
        asan occt-exports occt-exports-undefined clean_occt clean_occt_exportall clean_freetype clean_rapidjson clean_deps \
        clean_gen clean_dist clean_asan help


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Help
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

help:
	@echo "targets: env | deps (sources rapidjson freetype freeimage occt) | generate compile stubs wheel delocate test | wheels | asan"
	@echo "         check-parallel (after a change to the generator's parse or emit phase)"
	@echo "         occt-exports occt-exports-undefined (Windows, per OCCT release: deps/occt-windows-exports.txt)"
	@echo "         clean_deps clean_occt clean_occt_exportall clean_freetype clean_freeimage clean_rapidjson clean_gen clean_dist clean_asan"
	@echo "platform: $(PLATFORM)"


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Create the build environment
#
# The venv every other target uses, on PY_VERSION. Building on 3.14 still produces a cp312-abi3 wheel, because
# Py_LIMITED_API=0x030C0000 makes the extension loadable on 3.12 and everything after whatever built it
# (measured 2026-09-24) -- so pinning the development interpreter forward costs no compatibility.
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

env:
ifeq ($(PLATFORM),linux)
	@# uv here too, against the same pyproject dev group as the other platforms. The hand-written pip list this
	@# replaces had drifted: it was missing libclang, so `make generate` died with "No module named 'clang'"
	@# the first time a Linux tree was built by `make env` (2026-09-24). UV_PROJECT_ENVIRONMENT points uv at
	@# .venv-ml instead of .venv, and `uv venv --clear` replaces an existing environment -- `python -m venv` does not,
	@# which is why pinning the interpreter looked like a no-op until this was measured. --clear because uv 0.12
	@# no longer replaces one by itself ("A virtual environment already exists", 2026-09-28, uv 0.12.16 here and
	@# 0.12.18 in the manylinux image; both have -c/--clear).
	$(CONTAINER) "cd /work && UV_PROJECT_ENVIRONMENT=/work/.venv-ml uv venv --clear -p $(ML_SYSPY) /work/.venv-ml \
	    && UV_PROJECT_ENVIRONMENT=/work/.venv-ml uv sync --no-install-project"
else ifeq ($(PLATFORM),wasm)
	cd $(ROOT) && uv venv --clear -p $(PY_VERSION) $(WASM_VENV)
	cd $(ROOT) && UV_PROJECT_ENVIRONMENT=$(WASM_VENV) uv sync --no-install-project --group dev --group wasm
	bash -c 'set -euo pipefail; NANOCCT_WASM_ENV_ONLY=1 source "$(DEPS)/wasm-env.sh"; \
	    pyodide xbuildenv install "$$PYODIDE_XBUILDENV_VERSION"; \
	    pyodide xbuildenv install-emscripten; \
	    unset NANOCCT_WASM_ENV_ONLY; source "$(DEPS)/wasm-env.sh"; \
	    embuilder build libdlmalloc libcompiler_rt-legacysjlj libc++-legacyexcept libc++abi-legacyexcept libunwind-legacyexcept --pic'
else
	cd $(ROOT) && uv venv --clear -p $(PY_VERSION)
	@# --no-install-project: `uv sync` would build nanocct itself, which needs generated sources that do not exist
	@# yet on a fresh clone. The venv here carries the tooling (libclang, nanobind, pytest, mypy, ty); the extension
	@# modules come from `make compile`, and are imported from the staged tree rather than installed.
	cd $(ROOT) && uv sync --no-install-project
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Clean dependencies
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

# ---- dependencies ---------------------------------------------------------------------------------------------
# `make deps` builds them in the order OCCT needs: FreeType and RapidJSON first, then OCCT against both.

clean_occt:
ifeq ($(PLATFORM),wasm)
	rm -rf $(DEPS)/occt-build-wasm $(DEPS)/occt-wasm
else
	rm -rf $(DEPS)/occt-build $(DEPS)/occt $(DEPS)/occt-build.log
ifeq ($(PLATFORM),linux)
	rm -rf $(DEPS)/occt-build-ml $(DEPS)/occt-manylinux
endif
endif

clean_freetype:
ifeq ($(PLATFORM),wasm)
	rm -rf $(DEPS)/freetype-build-wasm $(DEPS)/freetype-wasm
else
	rm -rf $(DEPS)/freetype-build $(DEPS)/freetype
ifeq ($(PLATFORM),linux)
	rm -rf $(DEPS)/freetype-build-ml $(DEPS)/freetype-ml
endif
endif

clean_freeimage:
ifeq ($(PLATFORM),wasm)
	rm -rf $(DEPS)/freeimage-build-wasm $(DEPS)/freeimage-wasm
else
	rm -rf $(DEPS)/freeimage-build $(DEPS)/freeimage
	rm -rf $(DEPS)/freeimage-build-ml $(DEPS)/freeimage-ml
endif

clean_rapidjson:
	rm -rf $(DEPS)/rapidjson $(DEPS)/rapidjson-src $(DEPS)/rapidjson-1.1.0.tar.gz

clean_occt_exportall:
	rm -rf $(DEPS)/occt-exportall-build $(DEPS)/occt-exportall $(ROOT)/build-win-exportall

clean_deps: clean_occt clean_occt_exportall clean_freetype clean_freeimage clean_rapidjson


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Build dependencies
#
# deps/occt-src, deps/freetype-src and deps/freeimage-src are the *sources* and are deliberately not cleaned:
# fetching OCCT again is a long download, and re-cloning the other two is pointless --
# neither tree is patched (since 2026-09-25): symbols are kept in at link time and by -fvisibility=hidden.
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =


rapidjson: clean_rapidjson
	$(RUN_SH) $(DEPS)/fetch-rapidjson.sh

# The upstream sources, cloned at a pinned tag if they are not there yet (both scripts are idempotent, so the
# clean_* targets above may delete the builds without touching the checkouts -- a clone of OCCT is 144 MB).
sources:
	$(RUN_SH) $(DEPS)/fetch-occt-src.sh
	$(RUN_SH) $(DEPS)/fetch-freetype-src.sh
	$(RUN_SH) $(DEPS)/fetch-freeimage-src.sh

freetype: clean_freetype
	$(RUN_SH) $(DEPS)/fetch-freetype-src.sh
ifeq ($(PLATFORM),macos)
	$(RUN_SH) $(DEPS)/build-freetype-macos.sh
else ifeq ($(PLATFORM),windows)
	$(RUN_SH) $(DEPS)/build-freetype-windows.sh
else ifeq ($(PLATFORM),wasm)
	$(RUN_SH) $(DEPS)/build-freetype-wasm.sh
else
	$(RUN_SH) $(DEPS)/build-freetype-manylinux.sh
endif

freeimage: clean_freeimage
	$(RUN_SH) $(DEPS)/fetch-freeimage-src.sh
ifeq ($(PLATFORM),macos)
	$(RUN_SH) $(DEPS)/build-freeimage-macos.sh
else ifeq ($(PLATFORM),windows)
	$(RUN_SH) $(DEPS)/build-freeimage-windows.sh
else ifeq ($(PLATFORM),wasm)
	$(RUN_SH) $(DEPS)/build-freeimage-wasm.sh
else
	$(RUN_SH) $(DEPS)/build-freeimage-manylinux.sh
endif

occt: clean_occt
	@test -d $(DEPS)/rapidjson || { echo "run 'make rapidjson' first"; exit 1; }
	$(RUN_SH) $(DEPS)/fetch-occt-src.sh
ifeq ($(PLATFORM),macos)
	@test -d $(DEPS)/freetype || { echo "run 'make freetype' first"; exit 1; }
	@test -d $(DEPS)/freeimage || { echo "run 'make freeimage' first"; exit 1; }
	$(RUN_SH) $(DEPS)/build-occt-macos.sh
else ifeq ($(PLATFORM),windows)
	@test -d $(DEPS)/freetype || { echo "run 'make freetype' first"; exit 1; }
	@test -d $(DEPS)/freeimage || { echo "run 'make freeimage' first"; exit 1; }
	$(RUN_SH) $(DEPS)/build-occt-windows.sh
else ifeq ($(PLATFORM),wasm)
	@test -d $(DEPS)/freetype-wasm || { echo "run 'make PLATFORM=wasm freetype' first"; exit 1; }
	@test -d $(DEPS)/freeimage-wasm || { echo "run 'make PLATFORM=wasm freeimage' first"; exit 1; }
	$(RUN_SH) $(DEPS)/build-occt-wasm.sh
else
	@# On the host, not through $(CONTAINER): the script starts its own container (as build-freetype-manylinux.sh
	@# does). Run through run-manylinux.sh it would be docker inside docker -- "docker: command not found",
	@# which is what `make occt` did on Linux until 2026-09-24, when a build from a bare tree first reached it.
	$(RUN_SH) $(DEPS)/build-occt-manylinux.sh
endif

deps: clean_deps rapidjson freetype freeimage occt

# deps/occt-windows-exports.txt, the names the Windows DLLs export beyond Standard_EXPORT
# (deps/occt-windows-exports.cmake): on Windows, once per OCCT release and when the bindings need a name the list lacks
# (tests/test_occt_exports.py says so). Never in CI: it builds OCCT once more, with every function exported
# (deps/occt-exportall), and the modules against it (build-win-exportall), and reads what they import
# (tools/occt_exports.py). It regenerates src/ against that OCCT, so the tree is not the shipping generation afterwards.
# Then, as their own steps:
#     make occt generate          Production with the new list, and the generation against it
#     make occt-exports-undefined what that generation still drops, into the list's [undefined] section
#     make compile stubs wheel delocate test
occt-exports:
ifeq ($(PLATFORM),windows)
	$(MAKE) clean_occt_exportall
	@test -d $(DEPS)/rapidjson || { echo "run 'make rapidjson' first"; exit 1; }
	@test -d $(DEPS)/freetype || { echo "run 'make freetype' first"; exit 1; }
	@test -d $(DEPS)/freeimage || { echo "run 'make freeimage' first"; exit 1; }
	$(RUN_SH) $(DEPS)/fetch-occt-src.sh
	NANOCCT_OCCT_EXPORT_ALL=1 $(RUN_SH) $(DEPS)/build-occt-windows.sh
	$(MAKE) clean_gen
	cd $(ROOT) && "$(WIN_PY)" -m generator --occt $(DEPS)/occt-exportall $(TK_FLAGS)
	cd $(ROOT) && NANOCCT_OCCT_DIR=$(DEPS)/occt-exportall NANOCCT_BUILD_DIR=$(ROOT)/build-win-exportall \
	    $(RUN_SH) ./deps/build-nanocct-windows.sh
	cd $(ROOT) && "$(WIN_PY)" tools/occt_exports.py exports $(DEPS)/occt-exportall-build $(ROOT)/build-win-exportall \
	    $(DEPS)/occt-windows-exports.txt
else
	@echo "occt-exports reads Windows binaries: run it on Windows"; exit 1
endif

occt-exports-undefined:
ifeq ($(PLATFORM),windows)
	cd $(ROOT) && "$(WIN_PY)" tools/occt_exports.py undefined $(ROOT)/src/cpp $(DEPS)/occt-windows-exports.txt
else
	@echo "occt-exports-undefined reads a Windows generation: run it on Windows"; exit 1
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Generate the OCCT bindings
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

# Only the generated files. The headers in src/cpp/common/ (except ncollection_docs.h) are hand-written and tracked,
# as are src/nanocct/_templates.py and py.typed -- never `rm -rf src/cpp`, which once cost a whole Windows build.
clean_gen:
	rm -rf $(ROOT)/src/cpp/TK*
	rm -f  $(ROOT)/src/cpp/manifest.json $(ROOT)/src/cpp/toolkits.cmake $(ROOT)/src/cpp/common/ncollection_docs.h
	rm -rf $(ROOT)/src/cpp/occt-private
	find $(ROOT)/src/nanocct -mindepth 1 \( -name '_templates.py' -o -name 'py.typed' \) -prune -o -print0 \
	    | xargs -0 rm -rf
	@# The staged tree holds a copy of what was just removed, and the .pth keeps it importable -- without this,
	@# `import nanocct` would go on working after a clean and quietly serve the previous build.
	rm -rf $(STAGE_DIR)
	rm -f $(wildcard $(ROOT)/.venv/lib/python3.*/site-packages/_nanocct_dev.pth)


# $(PY), never `uv run`: uv syncs the project before running, which builds nanocct -- and that needs the generated
# sources this step is about to produce. On a fresh clone it fails on the missing src/cpp/toolkits.cmake.
generate: clean_gen
ifeq ($(PLATFORM),macos)
	cd $(ROOT) && $(PY) -m generator $(TK_FLAGS)
else ifeq ($(PLATFORM),windows)
	cd $(ROOT) && "$(WIN_PY)" -m generator $(TK_FLAGS)
else ifeq ($(PLATFORM),wasm)
	bash -c 'set -euo pipefail; source "$(DEPS)/wasm-env.sh"; cd "$(ROOT)"; \
	    NANOCCT_CLANG_ARGS="$$NANOCCT_WASM_CLANG_ARGS" "$(WASM_PY)" -m generator \
	        --occt "$(DEPS)/occt-wasm" --occt-src "$(DEPS)/occt-src" --target-platform Emscripten $(TK_FLAGS)'
else
	$(CONTAINER) "$(ML_PY) -m generator --occt /work/deps/occt-manylinux --occt-src /work/deps/occt-src $(TK_FLAGS)"
endif

# The parallel generation reproduces a serial one byte for byte, over three toolkits (tools/check_parallel.py). Run it
# after a change to the parse or the emit phase; it is not part of `make test`, because the serial run costs what the
# parallel one saves. It writes into a temporary directory and leaves src/ alone.
check-parallel:
ifeq ($(PLATFORM),macos)
	cd $(ROOT) && $(PY) tools/check_parallel.py
else ifeq ($(PLATFORM),windows)
	cd $(ROOT) && "$(WIN_PY)" tools/check_parallel.py
else
	$(CONTAINER) "cd /work && $(ML_PY) tools/check_parallel.py --occt /work/deps/occt-manylinux --occt-src /work/deps/occt-src"
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Compile the OCCT bindings
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

# cmake + ninja directly rather than `uv sync`, so the build reports progress ([12/45] Building CXX object ...)
# instead of sitting behind a spinner for a minute and a half, and so the three platforms have the same shape:
# build into a directory, stage it, and let stubs/test import the staged tree through PYTHONPATH. Installing into
# the venv belongs to the wheel path, not to the development loop.
compile:
ifeq ($(PLATFORM),macos)
	@# The deployment target the wheel is tagged with (MACOS_TARGET): the wheel is packed from these very modules. Without
	@# it they target the SDK's own version (26.0 here), which only the scikit-build-core build had overridden
	@# (pyproject.toml), and delocate refuses the wheel: "has a minimum target of 26.0" (2026-09-28).
	cd $(ROOT) && cmake -S . -B $(BUILD_DIR) -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_DEPLOYMENT_TARGET=$(MACOS_TARGET) \
	    -DPython_EXECUTABLE=$(ROOT)/.venv/bin/python -DNANOCCT_RAPIDJSON_DIR=$(DEPS)/rapidjson/include
	cd $(ROOT) && cmake --build $(BUILD_DIR) $(if $(NINJA_JOBS),--parallel $(NINJA_JOBS))
	$(RUN_SH) $(DEPS)/stage.sh $(BUILD_DIR) $(STAGE_DIR)
	@# Exactly one copy of the extension modules may be in a process: nanobind registers its types per domain, and
	@# a wheel-installed nanocct next to the staged one aborts the import with "Critical nanobind error".
	cd $(ROOT) && uv pip uninstall -q nanocct 2>/dev/null || true
else ifeq ($(PLATFORM),windows)
	cd $(ROOT) && $(RUN_SH) ./deps/build-nanocct-windows.sh
	$(RUN_SH) $(DEPS)/stage.sh $(BUILD_DIR) $(STAGE_DIR)
else ifeq ($(PLATFORM),wasm)
	bash -c 'set -euo pipefail; source "$(DEPS)/wasm-env.sh"; cd "$(ROOT)"; \
	    cmake -S . -B "$(BUILD_DIR)" -G Ninja -DCMAKE_BUILD_TYPE=Release \
	        -DCMAKE_TOOLCHAIN_FILE="$$PYODIDE_CMAKE_TOOLCHAIN" \
	        -DPython_EXECUTABLE="$(WASM_PY)" \
	        -DPython_INCLUDE_DIR="$$PYODIDE_PYTHON_INCLUDE" \
	        -DPython_SOABI="cpython-$(subst .,,$(PY_VERSION))-wasm32-emscripten" \
	        -DPython_SOSABI="abi3" \
	        -DCMAKE_SHARED_MODULE_SUFFIX=".so" \
	        -DCMAKE_FIND_ROOT_PATH="$(DEPS)/occt-wasm;$(DEPS)/freeimage-wasm;$(DEPS)/freetype-wasm" \
	        -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=BOTH \
	        -DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=BOTH \
	        -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=BOTH \
	        -DNANOCCT_OCCT_DIR="$(DEPS)/occt-wasm" \
	        -DNANOCCT_RAPIDJSON_DIR="$(DEPS)/rapidjson/include"; \
	    cmake --build "$(BUILD_DIR)" $(if $(NINJA_JOBS),--parallel $(NINJA_JOBS))'
	$(RUN_SH) $(DEPS)/stage.sh $(BUILD_DIR) $(STAGE_DIR)
else
	$(CONTAINER) "cmake -S /work -B /work/build-ml -G Ninja -DCMAKE_BUILD_TYPE=Release \
	    -DPython_EXECUTABLE=$(ML_PY) -DNANOCCT_OCCT_DIR=/work/deps/occt-manylinux \
	    -DNANOCCT_RAPIDJSON_DIR=/work/deps/rapidjson/include"
	$(CONTAINER) "ninja -k 0 $(if $(NINJA_JOBS),-j $(NINJA_JOBS)) -C /work/build-ml"
	$(CONTAINER) "/work/deps/stage.sh build-ml stage-ml"
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Build stubs
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

stubs:
ifeq ($(PLATFORM),macos)
	cd $(ROOT) && $(PY) -m generator.stubs
	$(RUN_SH) $(DEPS)/stage.sh $(BUILD_DIR) $(STAGE_DIR)          # the stubs are part of the staged tree
else ifeq ($(PLATFORM),windows)
	cd $(ROOT) && PYTHONPATH="$(STAGE_DIR)" "$(WIN_PY)" -m generator.stubs
	$(RUN_SH) $(DEPS)/stage.sh $(BUILD_DIR) $(STAGE_DIR)
else ifeq ($(PLATFORM),wasm)
	@# Not from the staged tree, as the other platforms do: the unrepaired Wasm extensions name libTK*.so without a
	@# path Pyodide's loader follows, so importing nanocct from stage-wasm fails with 'Failed to find dynamic library
	@# "libTKMath.so"' (LD_LIBRARY_PATH in the host environment does not help, measured). Only auditwheel-emscripten's
	@# repair makes it importable (the libraries copied into nanocct.libs/, ORIGIN-relative paths). The stubs must be
	@# in the final wheel, so they cannot come from it: this repairs a throwaway wheel, and `make delocate` repairs
	@# the final one.
	bash -c 'set -euo pipefail; source "$(DEPS)/wasm-env.sh"; cd "$(ROOT)"; \
	    tmp="$$(mktemp -d)"; trap "rm -rf \"$$tmp\"" EXIT; mkdir -p "$$tmp/repaired"; \
	    "$(WASM_PY)" -m generator.wheel "$(STAGE_DIR)" "$$tmp/raw" "pyemscripten_$${PYEMSCRIPTEN_PLATFORM_VERSION}_wasm32"; \
	    "$(WASM_PY)" -c "import glob, sys; from auditwheel_emscripten import repair; repair(glob.glob(sys.argv[1])[0], [sys.argv[2], sys.argv[3]], sys.argv[4], modify_rpath=True, mangle=True)" \
	        "$$tmp/raw/nanocct-*.whl" "$(DEPS)/occt-wasm/lib" "$(DEPS)/freeimage-wasm/lib" "$$tmp/repaired"; \
	    rm -rf "$(ROOT)/.venv-pyodide-stubs"; \
	    pyodide venv "$(ROOT)/.venv-pyodide-stubs"; \
	    "$(ROOT)/.venv-pyodide-stubs/bin/pip" install -q "$$tmp"/repaired/nanocct-*.whl; \
	    PYODIDE_PYTHON_EXEC="$(ROOT)/.venv-pyodide-stubs/bin/python" \
	        "$(WASM_PY)" -m generator.stubs --python "$(ROOT)/tools/pyodide-python"'
	$(RUN_SH) $(DEPS)/stage.sh $(BUILD_DIR) $(STAGE_DIR)
else
	$(CONTAINER) "cd /work && PYTHONPATH=/work/stage-ml $(ML_PY) -m generator.stubs"
	$(CONTAINER) "/work/deps/stage.sh build-ml stage-ml"
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Execute test
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

# The tests that start a child interpreter per test and check its output themselves (lifetime, memory audit, leak
# growth): every platform runs them in parallel with pytest-xdist, and the rest of the suite serially in one pytest.
# Their workers never import nanocct (the children do), so the leak check at interpreter exit loses nothing.
PARALLEL_TESTS     := tests/test_lifetime.py tests/test_memory_audit.py tests/test_leaks.py
SERIAL_TEST_ARGS   := tests -rs -p no:cacheprovider $(addprefix --ignore=,$(PARALLEL_TESTS))
PARALLEL_TEST_ARGS := -rs -p no:cacheprovider -n auto $(PARALLEL_TESTS)

test:
	@# The suite runs against what ships: the repaired wheel from `make delocate`, installed into a venv of its own with
	@# the dev tools (pytest, mypy, ty, libclang for the generator tests) -- not against the staged tree, and not in .venv,
	@# where the staged tree's .pth would put a second copy of the modules into the process (the one-copy rule).
	@# tools/pytest_leakcheck.py runs pytest and fails on nanobind's "leaked" report at interpreter exit, which comes after
	@# pytest's own summary (a reference cycle no garbage collector sees, R-KEPT). pytest's default output (a line per
	@# file, a dot per test) and -rs, which lists the skipped tests with their reasons in the summary, the same on all three.
	@wheels=$$(ls $(DIST_DIR)/nanocct-*.whl 2>/dev/null); \
	if [ $$(echo $$wheels | wc -w) -ne 1 ]; then echo "test: need exactly one repaired wheel in $(DIST_DIR) -- run make wheel delocate" >&2; exit 1; fi
ifeq ($(PLATFORM),macos)
	cd $(ROOT) && uv venv -q --clear -p $(PY_VERSION) $(TEST_VENV) \
	    && uv pip install -q --python $(TEST_VENV)/bin/python --group dev $(DIST_DIR)/nanocct-*.whl
	cd $(ROOT) && $(TEST_VENV)/bin/python tools/pytest_leakcheck.py $(SERIAL_TEST_ARGS)
	cd $(ROOT) && $(TEST_VENV)/bin/python tools/pytest_leakcheck.py $(PARALLEL_TEST_ARGS)
else ifeq ($(PLATFORM),windows)
	cd $(ROOT) && uv venv -q --clear -p $(PY_VERSION) $(TEST_VENV) \
	    && uv pip install -q --python "$(TEST_VENV)/Scripts/python.exe" --group dev $(DIST_DIR)/nanocct-*.whl
	cd $(ROOT) && "$(TEST_VENV)/Scripts/python.exe" tools/pytest_leakcheck.py $(SERIAL_TEST_ARGS)
	cd $(ROOT) && "$(TEST_VENV)/Scripts/python.exe" tools/pytest_leakcheck.py $(PARALLEL_TEST_ARGS)
else ifeq ($(PLATFORM),wasm)
	@# The serial part runs on two interpreters: Pyodide runs it with the command of the other platforms; the tests that
	@# cannot run inside it skip themselves there -- they start subprocesses, or run libclang, nanobind's sources, mypy
	@# and ty -- and the host runs exactly those. The parallel part runs on the host as everywhere; every test starts
	@# Pyodide as its child (NANOCCT_TEST_PYTHON).
	@# Every Pyodide interpreter is started by tools/pyodide-python (tools/pyodide_exec.mjs, PYODIDE_PYTHON_EXEC).
	bash -c 'set -euo pipefail; source "$(DEPS)/wasm-env.sh"; cd "$(ROOT)"; \
	    rm -rf "$(WASM_TEST_VENV)"; \
	    pyodide venv "$(WASM_TEST_VENV)"; \
	    "$(WASM_TEST_VENV)/bin/pip" install -q "$(DIST_DIR)"/nanocct-*.whl pytest numpy packaging typing-extensions; \
	    export PYTHONUNBUFFERED=1 PYODIDE_PYTHON_EXEC="$(WASM_TEST_VENV)/bin/python"; \
	    "$(WASM_PY)" tools/pytest_leakcheck.py --python "$(ROOT)/tools/pyodide-python" $(SERIAL_TEST_ARGS); \
	    uv venv -q --clear -p "$(PY_VERSION)" "$(WASM_HOST_TEST_VENV)"; \
	    uv pip install -q --python "$(WASM_HOST_TEST_VENV)/bin/python" --group dev numpy; \
	    pyodide_site=$$(echo "$(WASM_TEST_VENV)"/lib/python*/site-packages); \
	    host_site=$$(echo "$(WASM_HOST_TEST_VENV)"/lib/python*/site-packages); \
	    cp -a "$$pyodide_site"/nanocct "$$pyodide_site"/nanocct-*.dist-info "$$host_site/"; \
	    export NANOCCT_CLANG_ARGS="$$NANOCCT_WASM_CLANG_ARGS" NANOCCT_TEST_PYTHON="$(ROOT)/tools/pyodide-python"; \
	    "$(WASM_HOST_TEST_VENV)/bin/python" tools/pytest_leakcheck.py -rs -p no:cacheprovider \
	        tests/test_generator.py tests/test_nanobind_api.py tests/test_import.py \
	        tests/test_typing.py::test_type_checker_reports_exactly_the_marked_lines \
	        tests/test_typing.py::test_stub_errors_do_not_grow; \
	    "$(WASM_HOST_TEST_VENV)/bin/python" tools/pytest_leakcheck.py $(PARALLEL_TEST_ARGS)'
else
	$(CONTAINER) "cd /work && uv venv -q --clear -p $(ML_SYSPY) /work/.venv-test-ml \
	    && uv pip install -q --python /work/.venv-test-ml/bin/python --group dev /work/dist/nanocct-*.whl \
	    && xvfb-run -a /work/.venv-test-ml/bin/python tools/pytest_leakcheck.py $(SERIAL_TEST_ARGS) \
	    && /work/.venv-test-ml/bin/python tools/pytest_leakcheck.py $(PARALLEL_TEST_ARGS)"
endif


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Packaging - create wheels
#
# `make wheel` packs the staged tree -- the modules `make compile` built and the stubs `make stubs` wrote -- with
# generator/wheel.py (stdlib only). Until 2026-09-28 it ran `uv build`, i.e. scikit-build-core, which cannot pack without
# compiling, so every binding was compiled twice; on the slower CI runners that second compile was the longest step
# (Windows: more than 30 min). scikit-build-core stays the build backend for building from source (pip install .).
#
# A packed wheel is not portable: the extension modules find the OCCT libraries through an rpath into deps/, so the
# wheel works only on the machine that built it. The repair step copies those libraries in and rewrites the
# references to point inside the wheel. Each platform has its own tool, and each leaves the
# system's own libraries alone -- OpenGL and X11 belong to the host, never to the wheel (Build.md).
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

# CI runs exactly these targets: .github/workflows/build-wheels.yml.

DIST_DIR := $(ROOT)/dist
RAW_DIR  := $(DIST_DIR)/unrepaired

# The tag has to match what OCCT was built against (deps/build-occt-macos.sh sets 11.1). Without this the wheel is
# tagged macosx_11_0 and delocate warns that it will not in fact run on 11.0.
MACOS_TARGET := 11.1
OCCT_BIN_WIN := $(DEPS)/occt/win64/vc14/bin
FREEIMAGE_BIN_WIN := $(DEPS)/freeimage/bin

# The unrepaired wheel, packed from the staged tree: correct Python surface, but linked against deps/. The platform tag
# is the one each repair tool expects: macosx_11_0_<arch> (MACOS_TARGET 11.1 normalises to 11_0), linux_<arch> (auditwheel
# makes it manylinux_2_28_<arch>), win_amd64.
wheel: clean_dist
ifeq ($(PLATFORM),macos)
	cd $(ROOT) && $(PY) -m generator.wheel $(STAGE_DIR) $(RAW_DIR) macosx_11_0_$(shell uname -m)
else ifeq ($(PLATFORM),windows)
	cd $(ROOT) && "$(WIN_PY)" -m generator.wheel "$(STAGE_DIR)" "$(RAW_DIR)" win_amd64
else ifeq ($(PLATFORM),wasm)
	bash -c 'set -euo pipefail; source "$(DEPS)/wasm-env.sh"; cd "$(ROOT)"; \
	    "$(WASM_PY)" -m generator.wheel "$(STAGE_DIR)" "$(RAW_DIR)" "pyemscripten_$${PYEMSCRIPTEN_PLATFORM_VERSION}_wasm32"'
else
	$(CONTAINER) "cd /work && $(ML_PY) -m generator.wheel /work/stage-ml /work/dist/unrepaired linux_$(shell uname -m)"
endif


# The repair. Named `delocate` after the macOS tool because that is what the step is, on every platform. It takes the
# raw wheel `make wheel` left in dist/unrepaired and depends on no other target, so each step runs once.
delocate:
	@ls $(RAW_DIR)/nanocct-*.whl > /dev/null 2>&1 || { echo "delocate: no raw wheel in $(RAW_DIR) -- run make wheel first" >&2; exit 1; }
ifeq ($(PLATFORM),macos)
	MACOSX_DEPLOYMENT_TARGET=$(MACOS_TARGET) $(ROOT)/.venv/bin/delocate-wheel -w $(DIST_DIR) $(RAW_DIR)/*.whl
else ifeq ($(PLATFORM),windows)
	@# delvewheel cannot read a DLL search path from the binary the way rpath gives it on Unix, so it is told --
	@# both directories, ';'-separated (delvewheel repair --help): FreeImage.dll lives in its own install, not in OCCT's.
	@# The Visual C++ runtime folder of the building Visual Studio comes first: delvewheel prepends --add-path to PATH
	@# (delvewheel 1.13.1 __main__.py:114) and takes a DLL from the first PATH entry that has it, so msvcp140.dll is the
	@# copy Visual Studio's licence lets us redistribute, not System32's (deps/vc-redist-crt.sh says why), and
	@# tools/check_vc_runtime.py checks that the wheel carries exactly those files, but for the dependency names delvewheel
	@# renames (msvcp140_2.dll's on msvcp140.dll).
	crt="$$($(RUN_SH) $(DEPS)/vc-redist-crt.sh)" && cd $(ROOT) \
	    && "$(WIN_PY)" -m delvewheel repair --add-path "$$crt;$(OCCT_BIN_WIN);$(FREEIMAGE_BIN_WIN)" -w $(DIST_DIR) $(RAW_DIR)/*.whl \
	    && "$(WIN_PY)" tools/check_vc_runtime.py "$$crt" $(DIST_DIR)/nanocct-*.whl
else ifeq ($(PLATFORM),wasm)
	bash -c 'set -euo pipefail; source "$(DEPS)/wasm-env.sh"; cd "$(ROOT)"; mkdir -p "$(DIST_DIR)"; \
	    "$(WASM_PY)" -c "import glob, sys; from auditwheel_emscripten import repair; repair(glob.glob(sys.argv[1])[0], [sys.argv[2], sys.argv[3]], sys.argv[4], modify_rpath=True, mangle=True)" \
	        "$(RAW_DIR)/nanocct-*.whl" "$(DEPS)/occt-wasm/lib" "$(DEPS)/freeimage-wasm/lib" "$(DIST_DIR)"; \
	    pyodide auditwheel show "$(DIST_DIR)"/nanocct-*.whl'
else
	@# LD_LIBRARY_PATH for the same reason: the OCCT .so files name each other by SONAME and carry no RUNPATH.
	$(CONTAINER) "LD_LIBRARY_PATH=/work/deps/occt-manylinux/lib auditwheel repair \
	    --plat $(ML_PLAT) -w /work/dist /work/dist/unrepaired/*.whl"
endif
	@echo "repaired wheel:" && ls -lh $(DIST_DIR)/*.whl


wheels: generate compile stubs wheel delocate test


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# Clean distribution files
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

clean_dist:
	rm -rf $(DIST_DIR)

clean_asan:
	rm -rf $(ASAN_DIR)


# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =
# AddressSanitizer (macOS)
#
# OCCT and the bindings built with -fsanitize=address into build/asan -- OCCT once (~4 min, ~4 GB), the bindings from the
# current generated sources (~2.5 min) -- and a venv importing them; then the lifetime tests and the memory audit's
# scenarios run under ASan (tools/asan/run.sh): a read of freed memory aborts with ASan's report instead of passing by
# coincidence, as it can on a release build. Opt-in, not part of `wheels`. Needs `make deps generate compile stubs`
# (stage-mac holds the Python files and stubs). ASAN_TESTS: the pytest arguments (`make asan ASAN_TESTS=tests` runs
# the whole suite). tools/asan/run.sh alone repeats a run without rebuilding.
# = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = = =

ASAN_DIR   := $(ROOT)/build/asan
ASAN_TESTS ?= tests/test_lifetime.py tests/test_memory_audit.py
asan:
ifeq ($(PLATFORM),macos)
	@[ -f $(ASAN_DIR)/occt/lib/libTKernel.dylib ] || $(ROOT)/tools/asan/build-occt-macos.sh
	$(ROOT)/tools/asan/build-bindings-macos.sh
	cd $(ROOT) && uv venv -q --clear -p $(PY_VERSION) $(ASAN_DIR)/venv \
	    && uv pip install -q --python $(ASAN_DIR)/venv/bin/python --group dev -r pyproject.toml
	echo "$(ASAN_DIR)/stage" > "$$(ls -d $(ASAN_DIR)/venv/lib/python3.*/site-packages)/_nanocct_asan.pth"
	$(ROOT)/tools/asan/run.sh $(ASAN_TESTS)
else
	@echo "asan runs on macOS only so far (tools/asan)"; exit 1
endif


