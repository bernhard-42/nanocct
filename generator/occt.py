"""Locate OCCT modules, toolkits, packages and their headers in the source tree and install."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
import platform
from pathlib import Path

MODULES = ("FoundationClasses", "ModelingData", "ModelingAlgorithms", "Visualization",
           "ApplicationFramework", "DataExchange")


@dataclass
class Package:
    name: str
    toolkit: str
    module: str
    headers: list[str] = field(default_factory=list)   # basenames, in FILES.cmake order


@dataclass
class Toolkit:
    name: str
    module: str
    packages: list[Package] = field(default_factory=list)
    depends: list[str] = field(default_factory=list)   # other toolkits (from EXTERNLIB.cmake)


@dataclass
class OcctTree:
    src: Path          # deps/occt-src
    install: Path      # deps/occt
    toolkits: dict[str, Toolkit] = field(default_factory=dict)
    packages: dict[str, Package] = field(default_factory=dict)
    toolkit_of_header: dict[str, str] = field(default_factory=dict)   # "TDocStd_Document.hxx" -> "TKLCAF"
    private_dir: Path | None = None    # R-PRIVATE-HEADER: private headers the install lacks, copied from `src`
    target_platform: str | None = None # cross-compilation target (e.g. "Emscripten"); None = host platform.system()

    @property
    def include_dir(self) -> Path:
        """Where the install keeps the headers. OCCT's own layout differs by platform: `<install>/inc` on Windows
        (what its env.bat exports as CSF_OCCTIncludePath), `<install>/include/opencascade` elsewhere. The native
        layout is checked first, because a staged copy of another platform's headers can sit in the other location
        (it did on the Windows box, 2026-09-23) and silently parse the wrong OS's API."""
        candidates = [self.install / "inc", self.install / "include" / "opencascade"]
        if platform.system() != "Windows":
            candidates.reverse()
        for candidate in candidates:
            if candidate.is_dir():
                return candidate
        return candidates[-1]

    @property
    def version(self) -> str:
        """OCCT's version as Standard_Version.hxx defines it (OCC_VERSION_COMPLETE, e.g. "8.0.1"). OCCT has it only as
        a macro, no function a binding could call, so the generator records it in the manifest for the stubs' notice."""
        header = (self.include_dir / "Standard_Version.hxx").read_text(errors="replace")
        m = re.search(r'^\s*#\s*define\s+OCC_VERSION_COMPLETE\s+"([^"]+)"', header, flags=re.M)
        if m is None:
            raise RuntimeError(f"{self.include_dir / 'Standard_Version.hxx'}: no OCC_VERSION_COMPLETE")
        return m.group(1)

    @property
    def source_version(self) -> str:
        """The version of the source tree, from OCCT's adm/cmake/version.cmake (the file its build configures
        Standard_Version.hxx from): "8.0.2"."""
        text = (self.src / "adm" / "cmake" / "version.cmake").read_text()
        parts: list[str] = []
        for key in ("MAJOR", "MINOR", "MAINTENANCE"):
            m = re.search(rf"^\s*set\s*\(\s*OCC_VERSION_{key}\s+(\d+)\s*\)", text, flags=re.M)
            if m is None:
                raise RuntimeError(f"{self.src / 'adm' / 'cmake' / 'version.cmake'}: no OCC_VERSION_{key}")
            parts.append(m.group(1))
        return ".".join(parts)

    def link_closure(self, toolkit: str) -> set[str]:
        """The toolkit and everything it links transitively (EXTERNLIB.cmake); what the linker already sees."""
        seen: set[str] = set()
        todo = [toolkit]
        while len(todo) > 0:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            tk = self.toolkits.get(name)
            if tk is not None:
                todo += tk.depends
        return seen


_SET_RE = re.compile(r"set\s*\(\s*(\w+)\s*(.*?)\)", re.S)


def _cmake_list(path: Path) -> list[str]:
    """Items of the first set(<NAME> ...) whose NAME does not end in _LOCATION (FILES.cmake has two sets). Comments are
    removed first: `_SET_RE` ends the set at the first ')', and a comment can hold one -- ExtremaPC/FILES.cmake's
    "# Elementary curves (header-only, analytical solutions)" cut the list there and lost every ExtremaPC_* class, and
    the words of a multi-word comment after the first one were taken as items (2026-09-30)."""
    text = re.sub(r"#[^\n]*", "", path.read_text())
    for m in _SET_RE.finditer(text):
        name, body = m.group(1), m.group(2)
        if name.endswith("_LOCATION"):
            continue
        items: list[str] = []
        for tok in body.split():
            if tok.startswith("${"):
                continue
            items.append(tok)
        return items
    return []


_OCCT_LIBRARIES = re.compile(r"^\s*set\s*\(\s*OpenCASCADE_LIBRARIES\s+([^)]*)\)", re.M)


def installed_toolkits(install: Path) -> set[str] | None:
    """The toolkits the OCCT install was built with, as its own OpenCASCADEConfig.cmake lists them
    (OpenCASCADE_LIBRARIES; lib/cmake/opencascade on Unix, cmake/ on Windows). None for an install without that file
    (headers only)."""
    for config in (install / "lib" / "cmake" / "opencascade" / "OpenCASCADEConfig.cmake",
                   install / "cmake" / "OpenCASCADEConfig.cmake"):
        if config.is_file():
            m = _OCCT_LIBRARIES.search(config.read_text(errors="replace"))
            if m is None:
                raise RuntimeError(f"{config}: no OpenCASCADE_LIBRARIES")
            return {tk.strip() for tk in m.group(1).split(";") if tk.strip() != ""}
    return None


def load_tree(src: Path, install: Path, target_platform: str | None = None) -> OcctTree:
    tree = OcctTree(src=src, install=install, target_platform=target_platform)
    # The toolkit lists come from the sources and the headers from the install, so the two must be one OCCT. The prefix
    # carries no version (deps/occt): an install left from an older OCCT would otherwise be parsed against newer lists.
    if tree.version != tree.source_version:
        raise RuntimeError(f"OCCT install {install} is {tree.version}, the sources {src} are {tree.source_version}"
                           " -- rebuild the install (make occt) or pass the matching --occt / --occt-src")
    # TKOpenGles owns the OpenGl package it borrows only in an install that has it and not TKOpenGl: OCCT builds that
    # pair for Emscripten (also Android, iOS, WindowsStore), where its CMakeLists.txt sets USE_OPENGL=OFF and
    # USE_GLES2=ON and drops TKOpenGl. An install with both, or a headers-only one, keeps TKOpenGl as the owner.
    built = installed_toolkits(install)
    use_gles = built is not None and "TKOpenGles" in built and "TKOpenGl" not in built
    for module in MODULES:
        tk_list = src / "src" / module / "TOOLKITS.cmake"
        if not tk_list.exists():
            continue
        for tk_name in _cmake_list(tk_list):
            tk_dir = src / "src" / module / tk_name
            tk = Toolkit(name=tk_name, module=module)
            pkg_file = tk_dir / "PACKAGES.cmake"
            if pkg_file.exists():
                for raw_pkg in _cmake_list(pkg_file):
                    borrowed = "/" in raw_pkg
                    pkg_dir = (tk_dir / raw_pkg).resolve() if borrowed else (tk_dir / raw_pkg)
                    pkg_name = pkg_dir.name if (borrowed and use_gles and tk_name == "TKOpenGles") else raw_pkg
                    files_cmake = pkg_dir / "FILES.cmake"
                    headers: list[str] = []
                    if files_cmake.exists():
                        headers = [f for f in _cmake_list(files_cmake) if f.endswith(".hxx")]
                    pkg = Package(name=pkg_name, toolkit=tk_name, module=module, headers=headers)
                    tk.packages.append(pkg)
                    if not (use_gles and tk_name == "TKOpenGl" and pkg_name == "OpenGl"):
                        tree.packages[pkg_name] = pkg
            ext = tk_dir / "EXTERNLIB.cmake"
            if ext.exists():
                tk.depends = [d for d in _cmake_list(ext) if d.startswith("TK") and d != tk_name]
            tree.toolkits[tk_name] = tk
    # A toolkit can *borrow* another's package: TKOpenGles compiles the same sources as TKOpenGl and lists them as
    # "../TKOpenGl/OpenGl". The headers belong to the owner (TKOpenGl on desktop, TKOpenGles on GLES2/Emscripten).
    for pkg in tree.packages.values():
        if "/" in pkg.name:
            continue
        for header in pkg.headers:
            tree.toolkit_of_header[header] = pkg.toolkit
    return tree


_PXX_INCLUDE = re.compile(r'^\s*#\s*include\s*[<"](\w+\.pxx)[>"]', re.M)


# Binding-Rules.md R-PRIVATE-HEADER
def copy_private_headers(tree: OcctTree, dest: Path) -> list[str]:
    """Copy into `dest` every private header (`.pxx`) that an installed header -- or a header copied here -- includes and
    the install lacks, from the OCCT sources; return their names. OCCT 8.0.1 and 8.0.2 install `GeomBndLib_Line.hxx`,
    which includes `GeomBndLib_InfiniteHelpers.pxx`, but not that file: without it the public `GeomBndLib_Curve`,
    `GeomBndLib_Curve2d` and both `Line` classes could not be parsed or compiled. Derived from the installed headers, so a
    new packaging slip of the same kind is covered too; `dest` holds nothing else, so no installed header is shadowed."""
    in_source: dict[str, Path] = {}
    for p in sorted(tree.src.rglob("*.pxx")):
        in_source.setdefault(p.name, p)
    if dest.exists():
        for old in dest.glob("*.pxx"):
            old.unlink()
    copied: list[str] = []
    pending = [p for p in sorted(tree.include_dir.iterdir()) if p.suffix in (".hxx", ".h", ".pxx", ".lxx", ".gxx")]
    while len(pending) > 0:
        text = pending.pop().read_text(errors="replace")
        for name in _PXX_INCLUDE.findall(text):
            if (tree.include_dir / name).exists() or name in copied or name not in in_source:
                continue
            dest.mkdir(parents=True, exist_ok=True)
            target = dest / name
            target.write_bytes(in_source[name].read_bytes())
            copied.append(name)
            pending.append(target)                # what it includes counts too
    return sorted(copied)
