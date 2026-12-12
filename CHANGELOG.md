# Changelog

## Unreleased

**Changed:**

- The repository moved to the build123d organization: <https://github.com/build123d/nanocct> (the old address redirects)
- Building from source needs CMake 3.26 or newer, and `CMakeLists.txt` says so. It required 3.20, but the stable-ABI module (FindPython's `Development.SABIModule`) exists only since CMake 3.26, so CMake 3.20 to 3.25 stopped with "Could NOT find Python (missing: Development.SABIModule)"
- build123d runs on nanocct since its `main` of 2026-12-11, so the CI's third-party suites (nanocct-tests) test build123d's current `main` unchanged, with ocpsvg and ocp_gordon from PyPI, instead of a pinned commit ported by a patch

**New features:**

- A sixth wheel, for WebAssembly: `nanocct-<version>-cp312-abi3-pyemscripten_2026_0_wasm32.whl` (PEP 776, PEP 783), built for Pyodide 314.0.8 (CPython 3.14). OCCT's visualization is built for GLES2 there (WebGL 2): the `OpenGl` package comes from `TKOpenGles` and is imported as `nanocct.OpenGl` as everywhere else. `make PLATFORM=wasm` builds it (docs/Build.md); contributed by jdegenstein ([#4](https://github.com/build123d/nanocct/pull/4))
- Every "Build wheels" run uploads each platform's tested wheel as an artifact of the run, kept 7 days

**Fixes:**

- **Breaking:** out-parameters that OCCT also reads are in/out: the argument is taken again, and the value OCCT leaves in it is still returned. Bound as pure outputs, OCCT got 0, `False` or a null handle in their place. This affects 502 parameters of 346 overloads, in 330 members of 84 packages. Each member's signature before and after is in [BREAKING-CHANGES-8.0.2.2.md](https://github.com/build123d/nanocct/blob/main/BREAKING-CHANGES-8.0.2.2.md). A tolerance or parameter the call adjusts now goes in: `GeomProjLib.Curve2d_s(C, First, Last, S, Tolerance)` projects with the given tolerance ([#3](https://github.com/build123d/nanocct/issues/3)). So do a check object the call adds its messages to (`Interface_Check` in the IGES and STEP checks and readers, which dereferenced a null handle before) and an object to update or `None` to create one (`TPrsStd_Driver.Update(label, ais)`, `TDocStd_Application.Open(stream, doc)`, `PCDM_ReadWriter.FileFormat_s(stream, data)`). The same holds for state carried between calls and the min/max arrays of `HLRAlgo.UpdateMinMax_s`. The argument is required, as in C++, so these calls change. Each member was checked in OCCT's source (R-INOUT). A virtual takes the same in/out parameters in every class that overrides it (`Geom_Surface.TransformParameters(U, V, T)`)
- `make PLATFORM=wasm` starts Pyodide with emsdk's own node, not the first node on `PATH`. A newer node rejects `--experimental-wasm-stack-switching` ("node: bad option", Node 26), which stopped the WebAssembly stubs and tests

## v8.0.2.1 (2026-11-30)

**New features:**

- `nanocct.__version__`, the version of the installed nanocct (`importlib.metadata.version("nanocct")` gives the same)
- Members that read a text stream also take a binary file-like object, as `json.load` does: `BRepTools.Read_s(shape, io.BytesIO(data), BRep_Builder())` or a file opened `"rb"`. The bytes reach OCCT as they are; text file-like objects work as before, and the writers keep returning `str`

**Fixes:**

- `BOPTools_BoxPairSelector.Pairs()` and `BVH_ObjectSet__float__3.Objects()` raised `TypeError` on every call: the containers they return were not bound. They return `NCollection_LinearVector[BOPTools_BoxPairSelector.PairIDs]` and `NCollection_DynamicArray[BVH_Object__float__3]` now, and the iterator types of `BRepGraph_RefsWiresOfCoEdge` and `BRepGraph_RefsEdgesOfVertex` are bound (R-UNBOUND-TYPE)
- Members that could never be called are no longer bound: `Aspect_VKeySet.Mutex()` and `BRepGraphInc_Storage.CurrentShapesMutex()` (they return a `std::shared_mutex`, R-UNSUPPORTED), `Graphic3d_Layer.ArrayOfStructures()` and `Standard_ErrorHandler.Error()` (a `std::array` and a `std::variant` of types without a Python type, R-UNBOUND-TYPE). They raised `TypeError`, or returned `None` at best

## v8.0.2.0 (2026-11-25)

Built against OCCT 8.0.2, OCCT's second maintenance release of the 8.0 series, with fixes in fillets, lofts and pipes, Booleans, trimmed periodic geometry, meshing, hidden-line removal, BREP reading and STEP exchange ([release notes](https://github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_2))

**Changed:**

- The OCCT version is set in one place, `TAG` in `deps/fetch-occt-src.sh`, and the install prefixes carry no version (`deps/occt`, `deps/occt-manylinux`)
- Licensing: NOTICE and the wheels' `License-Expression` now also cover the third-party code inside OCCT's own sources (`Unicode-3.0`, `dtoa`, flex's `FlexLexer.h`, two `MIT` components, the Khronos OpenGL headers, `Bitstream-Vera`). It was in OCCT 8.0.1 too, and missing from the 8.0.1.x wheels
- The Windows wheel also bundles `msvcp140_2.dll` from the Visual C++ runtime: OCCT 8.0.2's TKG3d needs it (the three-argument `std::hypot`). delvewheel renames its dependency on `msvcp140.dll` to the bundled copy's name, which changes the file, so `tools/check_vc_runtime.py` now accepts a runtime DLL whose code, exports and imported functions are the original's
- `NCollection_LocalArray__double` moved from `nanocct.ApproxInt` to `nanocct.NCollection`, where every NCollection instantiation lives, and can be spelled `NCollection_LocalArray[float]`
- `NCollection_FlatMap` and `NCollection_FlatDataMap`, BRepGraph's maps, moved from `nanocct.BRepGraph` and `nanocct.BRepGraphInc` to `nanocct.NCollection`, named without the default hasher: `NCollection_FlatMap__BRepGraph_NodeId`, or `NCollection_FlatMap[BRepGraph_NodeId]`. As on the other maps, `Contained` returns copies, and `begin()`, `end()` and `GetHasher()` are not bound

**New features:**

- Windows binds what macOS and Linux bind: its OCCT DLLs also export the functions OCCT defines without `Standard_EXPORT` that the bindings call (`deps/occt-windows-exports.txt`). 178 members were missing on Windows, e.g. `BRepMesh_MeshTool.DumpTriangles`, and 29 classes and members left out on every platform for Windows' sake are bound everywhere, e.g. `RWObj_MtlReader`, `StepFile_ReadData` and `str()` of `IntRes2d_Transition`
- Members that write text take a keyword-only `precision_hint` (default 6, so the output is unchanged): `GeomTools.Write_s(curve, precision_hint=17)` writes a curve that reads back exactly. Writers that set their own precision, such as the BREP and geometry-set writers, override it, as in C++ (R-STREAM-OUT)
- `GeomBndLib_Curve` and `GeomBndLib_Curve2d` (the bounding boxes of any curve type), `GeomBndLib_Line` and `GeomBndLib_Line2d`. OCCT 8.0.2 does not install `GeomBndLib_InfiniteHelpers.pxx`, which their headers include; the generator now takes such private headers from the OCCT sources (R-PRIVATE-HEADER)
- `Standard.Atof` and `OCCT_Version_String`, `OCCT_Version_Double`, `OCCT_Version_String_Complete`, `OCCT_Version_String_Extended`, `OCCT_DevelopmentVersion`: they are declared inside `extern "C"`, which the generator skipped without a report line (R-NAMESPACE)
- Now callable: `BinTools_CurveSet.WriteCurve_s`, `BinTools_Curve2dSet.WriteCurve2d_s` and `BinTools_SurfaceSet.WriteSurface_s` return `bytes`, and `BinTools_ShapeReader.ReadLocation` takes a binary file-like (R-STREAM-WRAPPER)
- `Contained(key)` of `NCollection_Map`, `NCollection_DataMap` and `NCollection_IndexedMap`: a copy of the key, or a `(key, value)` tuple of copies, or `None` if the key is not in the map. `NCollection_IndexedDataMap.Contained` stays out: it does not compile in OCCT 8.0.2
- `BRepMesh_VertexTool`, the Delaunay mesher's vertex table, and `BRepMesh_DataStructureOfDelaun.Data()`, which returns it. 8.0.1.6 left both out because the class cannot be copied (R-NONCOPYABLE)
- NCollection containers of handles take `None`, the null handle, for elements, keys and values, e.g. `NCollection_HArray1[Standard_Transient].SetValue(i, None)`
- `ChFi3d_PerformElSpine` takes its guide and spine as inputs and returns both, as in C++ (R-INOUT)
- `NCollection_FlatMap` and `NCollection_FlatDataMap`: `len()`, `in`, iteration over the keys, `Seek` and `ChangeSeek`, and on the data map `m[k]`, `m[k] = v`, `del m[k]`, `m(k)` and `items()`, as on `NCollection_DataMap`

**Fixes:**

- A member destroyed twice, which crashed on Linux, when a Transient that is the first member of its owner was returned by reference and released, e.g. `HLRBRep_Surface.Surface()`. In 8.0.1.6 too (R-RESULT)
- `BRepExtrema_ProximityDistTool.PrjState`'s four-argument constructor and `GetPrjState()` are no longer bound: their type `BVH_Tools<double, 3>::BVH_PrjStateInTriangle` has no Python type, and they raised `TypeError` on every call (R-UNBOUND-TYPE)
- `NCollection_OccAllocator`'s `allocate`, `deallocate`, `construct`, `destroy` and `address` are no longer bound: they take raw pointers, and `NCollection_OccAllocator__int().deallocate(5, 1)` aborted the interpreter (R-UNSUPPORTED)
- `NCollection_LocalArray.ToArray1()` is a view the array guards: while it lives, a `Reallocate` or `Allocate` that would move the buffer raises `BufferError`. Before, the view read freed memory after such a call (R-VIEW-GUARD)
- `NCollection_FlatMap` and `NCollection_FlatDataMap` raise `BufferError` on an insertion or removal while an element reference lives, since both can move the entries; before, such a reference read freed memory (R-VIEW-GUARD)
- An `NCollection_Shared<T>` passed or returned by reference or pointer reached the other side at the wrong address, giving wrong results and crashes, e.g. `BRepMesh_DataStructureOfDelaun.ElementsOfDomain()` and `BRepMesh_Delaun.AddVertices` (27 members, all but one in BRepMesh; R-MI-REF)
- A crash when an element that is itself a container -- an edge's list of faces in an `IndexedDataMap` -- was overwritten in place (`Substitute`, or `Bind` or `m[k] = v` on a bound key, of a `DataMap` or `IndexedDataMap`) while an element of that inner list, taken with its `Iterator`'s `ChangeValue()`, was still held: the overwrite is now refused with `BufferError` until that element is released (`el = None`), as removing it already was (R-VIEW-GUARD)
- `m[k]` of an `NCollection_DataMap` raises `KeyError` for a key that is not bound, as a `dict` does and as `del m[k]` already did; it raised OCCT's `Standard_NoSuchObject`. `m(k)` and `Find(k)` keep OCCT's exception
- The docstrings of `a[i]` and `a(i)` of the NCollection containers say that they hand out a copy, and those of the `NCollection_Array1` and `NCollection_DynamicArray` constructors describe the constructors that are bound
- A file-like object passed to a reading member was left at its end, so a second read found nothing. It now moves on by what OCCT read, as the C++ stream does: two `GeomTools.GetReal_s(stream)` calls read two values (R-STREAM-IN)

## v8.0.1.6 (2026-11-19)

- Licensing: each wheel declares the licences of what it contains instead of `Apache-2.0`: `Apache-2.0 AND LGPL-2.1-only WITH OCCT-exception-1.0` for nanocct and OCCT, followed by every bundled or compiled-in component of that platform's wheel (the Linux system libraries only in the Linux wheels, the Microsoft runtime only in the Windows wheel), written by `generator/wheel.py` from `licenses/components.toml`; `pyproject.toml` declares the licence `dynamic`. Licence texts that do not match an SPDX licence under SPDX's matching rules get a `LicenseRef-`. The docstrings of the type stubs reproduce OCCT header documentation, which as source text stays under LGPL-2.1 with the Open CASCADE exception, so each stub file as a whole is now distributed under `LGPL-2.1-only WITH OCCT-exception-1.0`; a comment at the top of every `.pyi` says so, with the OCCT and nanocct versions it was made from, and NOTICE and the README say so too. NOTICE and `licenses/` now also cover the libraries the repair tools bundle: on Linux fontconfig 2.13.1, FreeType 2.9.1, libpng 1.6.34, bzip2 1.0.6 and libuuid from the AlmaLinux 8 build image (with their licence texts and where their source is), on Windows the Microsoft Visual C++ runtime `msvcp140.dll` (`licenses/Microsoft-VC-Runtime.txt`). The Windows wheel now takes `msvcp140.dll` from the building Visual Studio's own runtime folder, which its licence lets a licensed user redistribute, instead of from System32, where `delvewheel` had found an older 14.40 on the GitHub runner; the build checks the bundled file is byte-identical to that original. NOTICE said before that FreeType is not a separate file in the distribution, which was not true for the Linux wheels. A test checks each repaired wheel's bundled libraries and its `License-Expression` against `licenses/components.toml`

- `AddOns.Tessellator.EdgeSegments` returns one entry per edge of the shape's edge map (`TopExp.MapShapes`), in its order: an edge without a face, without a triangulation on its face or without a polygon on that triangulation keeps its entry, with 0 segments and its curve type (`GeomAbs_OtherCurve` for an edge without face and without 3D curve), where it was left out before. Entry i is now always edge index i, also when a face cannot be meshed; before, every edge after the first one left out carried the index of another edge. Shapes whose faces all mesh get the same arrays as before

## v8.0.1.5 (2026-10-23)

- Window handles (`Aspect_Drawable`, `Aspect_Handle`) are Python ints on every platform, as they already were on macOS and Linux; on Windows the 8 parameters and 15 results spelled with them were left out before. `Aspect_NeutralWindow.SetNativeHandle` among them puts an OCCT view into another toolkit's window, `SetNativeHandle(widget.winId())` with Qt. New binding rule R-NATIVE-HANDLE
- Windows: `WNT_WClass` is constructible -- its window-procedure parameter is left out, and OCCT then uses `DefWindowProcW` -- so Python can create a real `WNT_Window`
- New examples: `examples/simple_window.py`, a box in a native OCCT window on macOS, Windows and Linux (it replaces `window.py`), and `examples/qt_viewer.py`, OCCT in a PySide6 window with OCCT's own navigation, face selection and view cube, the same on Retina and other screens
- Building from source on Windows with MSVC 14.51 (Visual Studio 18): the generator's parse of the OCCT headers failed in every package with `use of undeclared identifier '__builtin_verbose_trap'`, because that STL's assertion macros use a clang 19 builtin under clang and the pip libclang is 18.1.1. The parse now defines `_MSVC_STL_USE_ABORT_AS_DOOM_FUNCTION`, the STL's own switch to `abort()` for those macros; the generated bindings are unchanged

## v8.0.1.4 (2026-10-21)

- `AddOns.ShapeClean.ShapeUpgrade_UnifySameDomain` works around a third defect, in OCCT's face merging: a face merged with its mirror image (a mirrored revolved part) became two faces, one not closed, or was left with shifted curves when OCCT gave the merge up. A group OCCT broke gets its input faces back; merges OCCT gets right stay
- `AddOns.ShapeClean.ShapeUpgrade_UnifySameDomain` works around a second defect of OCCT's edge merging: after merging an edge from several pieces, OCCT can recompute its curve in the face's parameter space one period away on a periodic face, so a hole through a cylindrical face across its period line left the face invalid. The merged curve is moved back to where its pieces were (an exact translation); the merge itself is OCCT's

## v8.0.1.3 (2026-10-12)

- macOS x86_64: an OCCT exception unwinding through one of 309 OCCT functions with a large stack frame (`ChFi3d_FilBuilder::PerformTwoCorner` in a failing fillet, `ShapeFix::SameParameter`, …) could crash the process, because their compact unwind entries read the frame size from the wrong bytes. OCCT is now built without `-fomit-frame-pointer` on x86_64 (the Default profile instead of Production), and the build checks the wheel's unwind entries (`tools/check_compact_unwind.py`)
- The `TopoDS` casts (`TopoDS.Vertex`, `Edge`, `Wire`, `Face`, `Shell`, `Solid`, `CompSolid`, `Compound`) hand back their argument when it already is an object of the target class, as the C++ reference does: the result is the same object, so moving one moves the other. They returned a copy before, so a shape built from another shape's `TopoDS` object stayed behind when that object was moved. An argument of another class (a `TopoDS_Shape` object) still gets a copy. New binding rule R-CAST
- The same for every other reference result that can be one of its arguments or `self` (46 call sites): `BRepBuilderAPI_Sewing.Modified(S)` of a shape sewing did not modify, `BRepOffset_Analyse.EdgeReplacement`, `ChFi2d_Builder.BasisEdge`, `SelectBasics_PickResult.Min_s`, `NCollection_String.Assign` and others return that argument's object instead of a copy when its class is exactly the result's; any other result, an argument of a derived class included (a `TopoDS_Face` given to `Sewing.Modified`), is still a copy

## v8.0.1.2 (2026-10-10)

- Metadata completed for the PyPI release: description (the Readme, with absolute links so that it renders on PyPI), author, keywords, classifiers and project URLs

## v8.0.1.1 (2026-10-03)

**Breaking changes**

- The zero-copy array views are reached through numpy's `__array__`, `np.asarray(obj)`, instead of the six `…Array()` accessors

**Lifetimes and memory safety**

- An object keeps alive what it holds a pointer or reference to: constructor arguments (from its whole layout: base members, typedef'd pointers, members held by value, `void*` members), method arguments it keeps the address of, and what its constructors and methods keep, as long as its C++ object lives
- A `T*` method result keeps its object alive; a value holding pointers keeps what produced it; an OCAF label keeps its data and its document, and an object holding labels keeps the document it was given
- A class holding an allocator keeps itself alive for the Transients it hands out
- No copy of a class whose destructor frees what it points to; a copy keeps what its original holds; pointer members are read-only copies
- A `const T&` result of a class that cannot be copied is returned by reference (the process aborted before), and so are `const&` results of the classes whose copy drops state
- `NCollection_LinearVector.ToArray1()` keeps the vector alive
- A container's live iterators go stale instead of blocking it; a call that would invalidate a live view or numpy array raises `BufferError`
- Memory guards: a leak check in `make test`, lifetime tests per ownership rule, `make asan`

**Fixes**

- macOS: OCCT's `down_cast` recognises template objects created by nanocct (a null handle and a segfault in `StepToTopoDS` before)
- One registry shared by all extension modules: an H-collection bound by one toolkit is accepted as `handle<Standard_Transient>` by every other
- The `ExtremaPC_*` classes are bound; more in/out parameters; handle fields accept `None`; static `T&` results are returned by reference
- An enum parameter takes its enumerators only, as in C++
- A class pointer accepts `None` also without a null default; `__bool__` of a null object is `not IsNull()`
- Static const class data members are read-only static properties; Windows: declaration-only statics link
- The `PLib`/`BSplCLib` overloads that take an array by its first element are not bound (OCCT read past a single `double`); `VrmlData` arrays are sequences; `char` is ASCII-only
- `operator!` and `end()` are not bound; members with unbound types and unreachable overloads are left out
- Images from memory and binary image streams

**Type stubs**

- The stubs are checked with mypy as part of the test suite (pinned per error code), and against the runtime members
- Fixes for NCollection generics, nested classes, enum defaults, `__eq__`/`__ne__`, names with leading or trailing underscores

**Documentation**

- `Pythonic-OCCT.md`: the Python additions to the OCCT API, for developers (operators, equality, enums, exceptions, iteration, streams, AddOns, null handles)
- The design documents are split into `docs/`, one document per topic, with one entry per binding rule

**Build and CI**

- The CI also tests the wheel on Python 3.12, the oldest version it supports
- The CI keeps the dependency caches alive

**Removed**

- The OCP compatibility shim and `nanocctbuild`: [nanocct-tests](https://github.com/bernhard-42/nanocct-tests) sets up build123d and the packages it builds on with nanocct

## v8.0.1.0 (2026-09-28)

- First release: nanobind bindings for the Python 3 stable ABI of Open CASCADE Technology 8.0.1, 45 toolkits (FoundationClasses, ModelingData, ModelingAlgorithms, Visualization without VTK, ApplicationFramework, DataExchange)
- One `cp312-abi3` wheel per platform: macOS arm64 and x86_64, Linux x86_64 and aarch64 (`manylinux_2_28`), Windows x64; the wheels bundle OCCT, FreeType and FreeImage, and ship type stubs
- The OCCT 8 collection classes as Python generics, out-parameters as results, data exchange in memory, zero-copy numpy views of OCCT's arrays
- An OCP compatibility shim wheel was released alongside
