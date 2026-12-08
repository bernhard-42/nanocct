"""The raw nanocct wheel, packed from the staged tree that `make compile` and `make stubs` produced. Stdlib only.

    python -m generator.wheel <stage-dir> <out-dir> <platform-tag>      e.g. stage-mac dist/unrepaired macosx_11_0_arm64

The build steps each run once: generate -> compile -> stubs -> wheel -> delocate -> test. Until 2026-09-28 the wheel
came from `uv build`, i.e. scikit-build-core, which cannot pack without compiling -- so every binding was compiled a
second time in its own build directory, the most expensive step on the slower CI runners. This packs what is already
built instead: the staged `nanocct/` (the .py and .pyi files, py.typed and the extension modules; `__pycache__` left
out), the metadata from pyproject.toml, the licence files it names (PEP 639) with the License-Expression of this
platform's wheel from licenses/components.toml, and a RECORD. The result has the files and metadata
of the wheel scikit-build-core made (compared 2026-09-28; only `Requires-Dist` keeps pyproject.toml's spelling,
`numpy>=2,<3` for scikit-build-core's `numpy<3,>=2`); the repair step (delocate, auditwheel, delvewheel) then
bundles the OCCT libraries as before. scikit-build-core stays the build backend for building from source.

The platform tag comes from the Makefile, which knows the platform: macosx_11_0_<arch> (the OCCT build's deployment
target, 11.1, normalises to 11_0), linux_<arch> (auditwheel turns it into manylinux_2_28_<arch>), win_amd64.
"""
from __future__ import annotations

import base64
import hashlib
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPONENTS = ROOT / "licenses" / "components.toml"


def pyproject() -> dict:
    """pyproject.toml, the one place nanocct's version is set: the wheel's metadata and nanocct.__version__ (written into
    the generated nanocct/__init__.py by the generator) both read it here."""
    return tomllib.loads((ROOT / "pyproject.toml").read_text())


def wheel_platform(platform_tag: str) -> str:
    """The platform of a wheel tag, as licenses/components.toml names it."""
    if platform_tag.startswith("macosx_"):
        return "macos"
    if platform_tag.startswith(("linux_", "manylinux")):
        return "linux"
    if platform_tag.startswith("win_"):
        return "windows"
    if platform_tag.startswith("pyemscripten_"):
        return "emscripten"
    raise ValueError(f"wheel: no platform for the tag {platform_tag!r}")


def license_expression(platform: str) -> str:
    """The License-Expression of the wheel for `platform`: the distinct licence terms of the components that wheel
    contains (licenses/components.toml), in the table's order. Per wheel, because the Core Metadata field "only applies
    to the Distribution Archive containing the metadata with this field" -- the Linux wheel's system libraries and the
    Windows wheel's Visual C++ runtime are not in the other wheels."""
    terms: list[str] = []
    for component in tomllib.loads(COMPONENTS.read_text())["component"]:
        if platform in component["platforms"]:
            terms += [t for t in component["spdx"] if t not in terms]
    return " AND ".join(terms)


def _digest(data: bytes) -> str:
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def _readme(readme: str) -> tuple[str, str]:
    """The long description and its content type from pyproject.toml's `readme` (a file name; .md or .rst)."""
    types = {".md": "text/markdown", ".rst": "text/x-rst"}
    path = ROOT / readme
    if path.suffix not in types:
        raise ValueError(f"readme {readme}: the content type of {path.suffix!r} files is not known")
    return path.read_text(encoding="utf-8"), types[path.suffix]


def _authors(authors: list[dict[str, str]]) -> list[str]:
    """Author / Author-email lines (core metadata) from pyproject.toml's `authors` tables."""
    named = [a["name"] for a in authors if "email" not in a]
    mailed = [f"{a['name']} <{a['email']}>" if "name" in a else a["email"] for a in authors if "email" in a]
    lines = []
    if len(named) > 0:
        lines.append(f"Author: {', '.join(named)}")
    if len(mailed) > 0:
        lines.append(f"Author-email: {', '.join(mailed)}")
    return lines


def _license_files(patterns: list[str]) -> list[str]:
    """The files the license-files globs of pyproject.toml match, sorted as one list (scikit-build-core's order)."""
    return sorted({path.relative_to(ROOT).as_posix() for pattern in patterns for path in ROOT.glob(pattern) if path.is_file()})


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    stage, out_dir, platform_tag = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3]
    package = stage / "nanocct"
    if not (package / "__init__.py").is_file():
        print(f"wheel: no staged package in {package} -- run make compile and make stubs first", file=sys.stderr)
        return 1

    settings = pyproject()
    project = settings["project"]
    name, version = project["name"], project["version"]
    py_api = settings["tool"]["scikit-build"]["wheel"]["py-api"]                # "cp312": the stable ABI floor
    tag = f"{py_api}-abi3-{platform_tag}"
    licenses = _license_files(project["license-files"])

    description, description_type = _readme(project["readme"])

    metadata = ["Metadata-Version: 2.4", f"Name: {name}", f"Version: {version}", f"Summary: {project['description']}"]
    metadata += [f"Keywords: {','.join(project['keywords'])}"]
    metadata += _authors(project["authors"])
    if "license" in project or "license" not in project.get("dynamic", []):
        print("wheel: pyproject.toml must declare license as dynamic -- the expression is per wheel", file=sys.stderr)
        return 1
    metadata += [f"License-Expression: {license_expression(wheel_platform(platform_tag))}"]
    metadata += [f"License-File: {rel}" for rel in licenses]
    metadata += [f"Classifier: {c}" for c in project["classifiers"]]
    metadata += [f"Requires-Python: {project['requires-python']}"]
    metadata += [f"Requires-Dist: {dep}" for dep in project["dependencies"]]
    metadata += [f"Project-URL: {label}, {url}" for label, url in project["urls"].items()]
    metadata += [f"Description-Content-Type: {description_type}", "", description]   # the body: the long description
    wheel = ["Wheel-Version: 1.0", "Generator: nanocct generator/wheel.py", "Root-Is-Purelib: false", f"Tag: {tag}"]

    info = f"{name}-{version}.dist-info"
    files: list[tuple[str, Path | None, bytes]] = []                       # (path in the wheel, source file, content)
    for path in sorted(package.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            files.append((path.relative_to(stage).as_posix(), path, path.read_bytes()))
    files += [(f"{info}/licenses/{rel}", ROOT / rel, (ROOT / rel).read_bytes()) for rel in licenses]
    files += [(f"{info}/METADATA", None, ("\n".join(metadata) + "\n").encode()),
              (f"{info}/WHEEL", None, ("\n".join(wheel) + "\n").encode())]
    record = "".join(f"{arc},{_digest(data)},{len(data)}\n" for arc, _, data in files) + f"{info}/RECORD,,\n"

    out_dir.mkdir(parents=True, exist_ok=True)
    whl = out_dir / f"{name}-{version}-{tag}.whl"
    with zipfile.ZipFile(whl, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, source, data in files:
            if source is None:
                z.writestr(arc, data)
            else:
                entry = zipfile.ZipInfo.from_file(source, arc)                 # keeps the file mode (and mtime)
                entry.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(entry, data)
        z.writestr(f"{info}/RECORD", record)
    print(f"{whl} ({whl.stat().st_size // (1024 * 1024)} MB, {len(files) + 1} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
