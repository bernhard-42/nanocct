_=== NOTE: This repo has been transferred to https://github.com/build123d/nanocct on Dec 11th, 2026 ===_

![](https://raw.githubusercontent.com/build123d/nanocct/main/nanocct.png)


# nanocct

**Open Cascade bindings created with nanobind for the stable ABI of Python 3**

---

[Open Cascade](https://github.com/Open-Cascade-SAS/OCCT) (OCCT) is a commonly used 3D CAD kernel for open source projects. It already has established Python bindings in [OCP](https://github.com/cadquery/OCP) and [pythonocc](https://github.com/tpaviot/pythonocc-core), and a whole ecosystem builds on them. _nanocct_ takes a different route, started fresh with OCCT 8 and [nanobind](https://github.com/wjakob/nanobind) and makes OCCT 8 available to Python, class for class and method for method, so that code reads like the OCCT reference manual.


## Design principles


_nanocct_ follows **3 design principles**:

1. **One wheel per platform for the stable ABI of Python 3**: The bindings are built with nanobind against the Python 3 stable ABI, so a single `cp312-abi3` wheel runs on 3.12, 3.13, 3.14 and later without a rebuild. ([Design 5.1](https://github.com/build123d/nanocct/blob/main/docs/Runtime.md#51-stable-abi))

2. **Coverage of Open Cascade**: Support of the OCCT modules *FoundationClasses*, *ModelingData*, *ModelingAlgorithms*, _Visualization_ (without _VTK_, which would break principle 1), _ApplicationFramework_, and _DataExchange_, and keep the syntax as near to the Open Cascade C++ API as possible ([Design 2](https://github.com/build123d/nanocct/blob/main/docs/Design.md#2-scope))

3. **Make the bindings Python'ish**: Provide addon features that make _nanocct_ fit well into the Python ecosystem, within the constraints of principle 2 (e.g. names stay OCCT's CamelCase). ([Design 2, Python additions](https://github.com/build123d/nanocct/blob/main/docs/Design.md#python-additions))


## Key features

From principle 2:

- **The OCCT reference manual is the documentation.** Names follow the OCCT headers, without renaming for Python taste, so the [Open Cascade reference manual](https://occt3d.com/dev/doc/refman/html/index.html) applies as it is. ([Design 3.1](https://github.com/build123d/nanocct/blob/main/docs/Conventions.md#31-naming-conventions))

From principle 3 (see [Pythonic-OCCT.md](https://github.com/build123d/nanocct/blob/main/Pythonic-OCCT.md)):

- **The OCCT 8 collection classes are Python generics.** `NCollection_IndexedDataMap[TCollection_AsciiString, TCollection_AsciiString]()` creates that instantiation, and `isinstance(x, NCollection_Array1)` holds for every array, whatever its element type. [Design 3.1](https://github.com/build123d/nanocct/blob/main/docs/Conventions.md#31-naming-conventions), [7a](https://github.com/build123d/nanocct/blob/main/docs/Binding-Rules.md#7a-ncollection-containers-hand-written-binders)
- **Zero-copy access to OCCT's arrays.** Triangulation nodes, triangles, UVs and normals, the `NCollection` arrays and `Image_PixMap` are numpy views of OCCT's own memory through `np.asarray(obj)`, not copies. ([Design 2, Python additions](https://github.com/build123d/nanocct/blob/main/docs/Design.md#python-additions))
- **Iterators.** `for e in TopExp_Explorer(shape, TopAbs_EDGE)` and `for x in array`: every OCCT iterator with `More()`/`Next()`/`Value()` and every `NCollection` container is a Python iterable. ([Design 2, Python additions](https://github.com/build123d/nanocct/blob/main/docs/Design.md#python-additions))
- **Out-parameters come back as results.** A C++ reference parameter that OCCT writes into is part of the Python return value: `curve, first, last = BRep_Tool.Curve_s(edge)`. ([Design 3.2](https://github.com/build123d/nanocct/blob/main/docs/Conventions.md#32-parameter-conventions))
- **Data exchange in memory.** An output stream is a returned `str` (`bytes` for binary formats), an input stream any file-like object: `BRepTools.Write_s(shape)` returns the BREP text, STEP and the OCAF documents work the same way. ([Design 3.2](https://github.com/build123d/nanocct/blob/main/docs/Conventions.md#32-parameter-conventions))
- **Type stubs in the package**, checked with mypy and ty as part of the test suite. ([Design 7b](https://github.com/build123d/nanocct/blob/main/docs/Binding-Rules.md#7b-type-stubs))

_nanocct_ ships a few selected **AddOns** ([Design 7](https://github.com/build123d/nanocct/blob/main/docs/Binding-Rules.md), R-ADDON): 
- C++ helpers where a Python loop over OCCT calls would dominate (`nanocct.AddOns.Tessellator`) 
- Workarounds (not patches and very rarely) for OCCT bugs that hit often and are not fixed upstream — each with a test that fails once OCCT fixes the bug, so it can be removed again (`nanocct.AddOns.ShapeClean.ShapeClean`)


## Validation

_nanocct_ **comes with its own test suite** of about 1 260 tests, run against the repaired wheel in a fresh environment by every build (`make test`), on all six platforms in CI. One test file per toolkit checks that the bindings behave as OCCT does; the generator itself is tested on synthetic headers that exercise its binding rules. Lifetime tests drop the owner or the result of every ownership rule in a fresh interpreter with the allocator's scribbling switched on, leak tests check that repeating each life cycle keeps memory flat, and the type stubs are checked with mypy and ty.

_nanocct_ is also **validated against real code.** The full test suites of nanocct-enabled versions of [build123d](https://github.com/gumyr/build123d) (2 780 tests), ocpsvg, ocp_gordon and ocp_tessellate run on _nanocct_ with the same outcome, test by test, as with the OCP bindings they were written for.


## A first look

```python
import numpy as np
from nanocct.BRep import BRep_Tool
from nanocct.BRepMesh import BRepMesh_IncrementalMesh
from nanocct.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from nanocct.BRepTools import BRepTools
from nanocct.TopAbs import TopAbs_ShapeEnum
from nanocct.TopExp import TopExp_Explorer
from nanocct.TopLoc import TopLoc_Location
import nanocct.TopoDS as TopoDS

shape = BRepPrimAPI_MakeCylinder(5.0, 10.0).Shape()
BRepMesh_IncrementalMesh(shape, 0.1)

for face in TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_FACE):
    mesh = BRep_Tool.Triangulation_s(TopoDS.Face(face), TopLoc_Location())
    nodes = np.asarray(mesh.InternalNodes())    # (N, 3) numpy view of OCCT's memory, no copy

edge = TopoDS.Edge(next(iter(TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_EDGE))))
curve, first, last = BRep_Tool.Curve_s(edge)    # out-parameters come back in the result
brep = BRepTools.Write_s(shape)                 # a BREP in memory, as str
```

## Status

- OCCT 8.0.2, 45 toolkits: FoundationClasses, ModelingData, ModelingAlgorithms, Visualization (without VTK), ApplicationFramework and DataExchange. [Design 2](https://github.com/build123d/nanocct/blob/main/docs/Design.md#2-scope)
- Built and tested on five platforms: macOS arm64 and x86_64, Linux x86_64 and aarch64 (`manylinux_2_28`) and Windows x64. The wheels bundle OCCT, FreeType and FreeImage; the only Python dependency is numpy.
- Install it from PyPI with `pip install nanocct`, download the wheels from the [release page](https://github.com/build123d/nanocct/releases), or build them from source with the `Makefile`. [Design 8](https://github.com/build123d/nanocct/blob/main/docs/Build.md)
- Porting from OCP: [Design 10](https://github.com/build123d/nanocct/blob/main/docs/Porting.md)
- Breaking changes in 8.0.2.2: out-parameters that OCCT also reads are arguments again (R-INOUT), so the signatures of 330 members changed. Each one, before and after, is in [BREAKING-CHANGES-8.0.2.2.md](https://github.com/build123d/nanocct/blob/main/BREAKING-CHANGES-8.0.2.2.md)

## How to start with build123d on nanocct

[nanocct-tests](https://github.com/build123d/nanocct-tests) sets up a Python environment with nanocct, build123d (its current `main`, which runs on nanocct) and the packages build123d and its viewer build on, and runs their test suites:

```bash
git clone https://github.com/build123d/nanocct-tests
cd nanocct-tests
make env
source .venv/bin/activate
```

It installs the nanocct wheel of the latest [release](https://github.com/build123d/nanocct/releases), or the one you copy into its `wheels/` folder (a wheel built here lands in `dist/`).

## How to build nanocct

Prerequisites: `git`, `curl`, [uv](https://docs.astral.sh/uv/), CMake and Ninja; on macOS the Xcode command line tools, on Linux Docker (the build runs in a `manylinux_2_28` container), on Windows Git Bash and the Visual Studio Build Tools (MSVC). [Design 4](https://github.com/build123d/nanocct/blob/main/docs/Toolchain.md), [Design 8](https://github.com/build123d/nanocct/blob/main/docs/Build.md)

- Clone the repo

    ```bash
    git clone https://github.com/build123d/nanocct
    cd nanocct
    ```

- Create the Python environment the build uses (`.venv`)

    ```bash
    make env
    ```

- Build the dependencies OCCT 8.0.2, FreeType, FreeImage and RapidJSON

    ```bash
    make deps
    ```

- Build the bindings: generate, compile, stubs, pack and repair the wheel, test the repaired wheel in a fresh environment -- the wheel lands in `dist/`

    ```bash
    make wheels
    ```

## License

nanocct makes use of and is based on facilities provided by the Open CASCADE Technology software.

- **nanocct's own code** is Apache-2.0 ([LICENSE](https://github.com/build123d/nanocct/blob/main/LICENSE)). Third-party material retains its own licensing, as described below.
- **The wheels as a whole** carry, besides nanocct's own code:
    - the OCCT libraries, under LGPL-2.1 with the Open CASCADE exception 1.0. They are separate shared libraries, so you can replace them with an interface-compatible modified build, preserving the file names and ABI the wheel expects; building from the same OCCT version is the recommended starting point;
    - the type stubs (`.pyi`), whose docstrings reproduce and adapt OCCT's header documentation: each stub file as a whole is under LGPL-2.1 with the Open CASCADE exception 1.0, and says so at its top;
    - FreeImage and FreeType;
    - on Linux, fontconfig and the system libraries it needs;
    - on Windows, the Microsoft Visual C++ runtime.

[licenses/README.md](https://github.com/build123d/nanocct/blob/main/licenses/README.md) lists every component with its licence, its SPDX identifier and how it reaches the wheel, and how each wheel's licence expression is made up; [NOTICE](https://github.com/build123d/nanocct/blob/main/NOTICE) gives the attributions and where the sources are.
