# Breaking changes in nanocct 8.0.2.2

nanocct 8.0.2.2 binds out-parameters that OCCT also reads as in/out parameters (Binding-Rules R-INOUT). This changes the Python signature of 330 members in 84 packages: 502 parameters of 346 C++ overloads, 276 of them handles. Each member is listed below, with its signature in 8.0.2.1 (**B:**) and in 8.0.2.2 (**A:**).

## What changed

A non-const reference parameter of a primitive, an enum or a `handle<T>` (and a non-const fixed-size array) is an out-parameter in nanocct: it is dropped from the Python signature and its value is returned (R-OUT, R-OUT-HANDLE, R-FIXED-ARRAY). For the members below, OCCT also reads the incoming value, but nanocct 8.0.2.1 always passed 0, `False` or a null handle. Some were therefore unusable. `GeomProjLib.Curve2d_s` always projected with the tightest tolerance ([#3](https://github.com/build123d/nanocct/issues/3)). The IGES and STEP checks dereferenced the null `Interface_Check` handle they were given.

In 8.0.2.2 such a parameter is an argument again, at its C++ position, and its value after the call is still returned:

- The parameter is required, as in C++. There is no default.
- What a call returns is unchanged: the same tuple as before.
- A virtual takes the same in/out parameters in every class that overrides it. For example, `TransformParameters(U, V, T)` on every `Geom_Surface`, and `NewCurve2d` on every `BRepTools_Modification`.
- In an in/out member, an out-parameter that some path of the C++ code leaves unwritten is in/out too, since its incoming value can come back unchanged. An out-parameter that every path writes stays a pure output.
- Where the in/out parameter was part of an R-COLLISION suffix, the Python name changes with it: `GeomProjLib.Curve2d_s__float(C, First, Last, S)` is now `GeomProjLib.Curve2d_s(C, First, Last, S, Tolerance)`.

Each member was checked against OCCT 8.0.2's source: the incoming value is read, or a handle's object is used, before the parameter is assigned. The entries are in `generator/overrides.toml [inout]`, each with the source line of the read.

## How to update a call

Pass the value OCCT should start from at the parameter's position, for example:

- the tolerance to approximate with: `GeomProjLib.Curve2d_s(C, First, Last, S, 1e-2)`;
- the check object that collects the messages: `Interface_Check()`;
- the object to update, or `None` to have one created: `driver.Update(label, None)`, `app.Open(stream, None)`, `PCDM_ReadWriter.FileFormat_s(stream, None)`.

To get exactly what 8.0.2.1 passed, use `0`, `0.0`, `False`, `None`, or for an enum its zero value. A member that uses the handle's object needs an object. With `None` it dereferences a null handle and the interpreter crashes, in 8.0.2.2 as in every call in 8.0.2.1, because nanocct adds no null check of its own (R-NULL). For example, `VrmlAPI_Writer().SetEmissiveColorToMaterial(None, colors)` ends in a segmentation fault, while with a `Vrml_Material` it returns that object, updated.

## How this list was made

B and A are nanobind's signature lines of the installed 8.0.2.1 and 8.0.2.2 wheels (`__nb_signature__`). A line is listed when the overload's signature exists in only one of the two wheels, so overloads the change did not touch are left out. Each B line is followed by the A line of the same overload: the same parameters and return type once the in/out parameters are left out. Package prefixes of types are dropped (`nanocct.Geom.Geom_Curve` is written `Geom_Curve`), and a default that is an object is written `...`.

## Changed members

### AIS

#### AIS_InteractiveContext.EntityOwners (in/out: theOwners)

- B: `EntityOwners(self, theIObj: AIS_InteractiveObject | None, theMode: int = -1) -> NCollection_Shared__NCollection_IndexedMap__Handle_SelectMgr_EntityOwner`
- A: `EntityOwners(self, theOwners: NCollection_Shared__NCollection_IndexedMap__Handle_SelectMgr_EntityOwner | None, theIObj: AIS_InteractiveObject | None, theMode: int = -1) -> NCollection_Shared__NCollection_IndexedMap__Handle_SelectMgr_EntityOwner`

### ApproxInt

#### ApproxInt_SvSurfaces.Compute (in/out: u1, u2, v1, v2)

- B: `Compute(self, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`
- A: `Compute(self, u1: float, v1: float, u2: float, v2: float, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`

### BOPTools

#### BOPTools_AlgoTools2D.MakePCurveOnFace (in/out: aToler)

- B: `MakePCurveOnFace_s(aF: TopoDS_Face, C3D: Geom_Curve | None, aT1: float, aT2: float, theContext: IntTools_Context | None = None) -> tuple[Geom2d_Curve, float]`
- A: `MakePCurveOnFace_s(aF: TopoDS_Face, C3D: Geom_Curve | None, aT1: float, aT2: float, aToler: float, theContext: IntTools_Context | None = None) -> tuple[Geom2d_Curve, float]`

### BRepApprox

#### BRepApprox_TheImpPrmSvSurfacesOfApprox.Compute (in/out: u1, u2, v1, v2)

- B: `Compute(self, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`
- A: `Compute(self, u1: float, v1: float, u2: float, v2: float, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`

#### BRepApprox_ThePrmPrmSvSurfacesOfApprox.Compute (in/out: u1, u2, v1, v2)

- B: `Compute(self, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`
- A: `Compute(self, u1: float, v1: float, u2: float, v2: float, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`

### BRepClass3d

#### BRepClass3d_SolidExplorer.FindAPointInTheFace (in/out: Param, u, v)

- B: `FindAPointInTheFace_s(F: TopoDS_Face, P: gp_Pnt, theVecD1U: gp_Vec, theVecD1V: gp_Vec) -> tuple[bool, float, float, float]`
- A: `FindAPointInTheFace_s(F: TopoDS_Face, P: gp_Pnt, u: float, v: float, Param: float, theVecD1U: gp_Vec, theVecD1V: gp_Vec) -> tuple[bool, float, float, float]`
- B: `FindAPointInTheFace_s__float(F: TopoDS_Face, P: gp_Pnt) -> tuple[bool, float]`
- A: `FindAPointInTheFace_s(F: TopoDS_Face, P: gp_Pnt, Param: float) -> tuple[bool, float]`
- B: `FindAPointInTheFace_s__float__float__float(F: TopoDS_Face, P: gp_Pnt) -> tuple[bool, float, float, float]`
- A: `FindAPointInTheFace_s(F: TopoDS_Face, P: gp_Pnt, u: float, v: float, Param: float) -> tuple[bool, float, float, float]`

#### BRepClass3d_SolidExplorer.PointInTheFace (in/out: Index, Param, u, v)

- B: `PointInTheFace(self, F: TopoDS_Face, P: gp_Pnt) -> tuple[bool, float, float, float, int]`
- A: `PointInTheFace(self, F: TopoDS_Face, P: gp_Pnt, u: float, v: float, Param: float, Index: int) -> tuple[bool, float, float, float, int]`
- B: `PointInTheFace(self, F: TopoDS_Face, P: gp_Pnt, surf: BRepAdaptor_Surface | None, u1: float, v1: float, u2: float, v2: float) -> tuple[bool, float, float, float, int]`
- A: `PointInTheFace(self, F: TopoDS_Face, P: gp_Pnt, u: float, v: float, Param: float, Index: int, surf: BRepAdaptor_Surface | None, u1: float, v1: float, u2: float, v2: float) -> tuple[bool, float, float, float, int]`
- B: `PointInTheFace(self, F: TopoDS_Face, P: gp_Pnt, surf: BRepAdaptor_Surface | None, u1: float, v1: float, u2: float, v2: float, theVecD1U: gp_Vec, theVecD1V: gp_Vec) -> tuple[bool, float, float, float, int]`
- A: `PointInTheFace(self, F: TopoDS_Face, P: gp_Pnt, u: float, v: float, Param: float, Index: int, surf: BRepAdaptor_Surface | None, u1: float, v1: float, u2: float, v2: float, theVecD1U: gp_Vec, theVecD1V: gp_Vec) -> tuple[bool, float, float, float, int]`

### BRepFeat

#### BRepFeat_MakeRevolutionForm.Init (in/out: Sliding)

- B: `Init(self, Sbase: TopoDS_Shape, W: TopoDS_Wire, Plane: Geom_Plane | None, Axis: gp_Ax1, Height1: float, Height2: float, Fuse: int) -> bool`
- A: `Init(self, Sbase: TopoDS_Shape, W: TopoDS_Wire, Plane: Geom_Plane | None, Axis: gp_Ax1, Height1: float, Height2: float, Fuse: int, Sliding: bool) -> bool`

### BRepLib

#### BRepLib_ValidateEdge.UpdateTolerance (in/out: theToleranceToUpdate)

- B: `UpdateTolerance(self) -> float`
- A: `UpdateTolerance(self, theToleranceToUpdate: float) -> float`

### BRepMesh

#### BRepMesh_ShapeTool.AddInFace (in/out: theTriangulation)

- B: `AddInFace_s(theFace: TopoDS_Face) -> Poly_Triangulation`
- A: `AddInFace_s(theFace: TopoDS_Face, theTriangulation: Poly_Triangulation | None) -> Poly_Triangulation`

### BRepOffset

#### BRepOffset_SimpleOffset.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

### BRepTools

#### BRepTools_CopyModification.NewCurve2d (in/out: theCurve, theTol)

- B: `NewCurve2d(self, theEdge: TopoDS_Edge, theFace: TopoDS_Face, theNewEdge: TopoDS_Edge, theNewFace: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, theEdge: TopoDS_Edge, theFace: TopoDS_Face, theNewEdge: TopoDS_Edge, theNewFace: TopoDS_Face, theCurve: Geom2d_Curve | None, theTol: float) -> tuple[bool, Geom2d_Curve, float]`

#### BRepTools_GTrsfModification.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### BRepTools_Modification.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### BRepTools_NurbsConvertModification.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### BRepTools_TrsfModification.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

### BSplCLib

#### BSplCLib_CacheParams.LocateParameter (in/out: theParameter)

- B: `LocateParameter(self, theFlatKnots: NCollection_Array1__double) -> float`
- A: `LocateParameter(self, theParameter: float, theFlatKnots: NCollection_Array1__double) -> float`

#### BSplCLib.LocateParameter (in/out: Index)

- B: `LocateParameter_s(Degree: int, Knots: NCollection_Array1__double, Mults: NCollection_Array1__int | None, U: float, Periodic: bool) -> tuple[int, float]`
- A: `LocateParameter_s(Degree: int, Knots: NCollection_Array1__double, Mults: NCollection_Array1__int | None, U: float, Periodic: bool, Index: int) -> tuple[int, float]`

### CDF

#### CDF_Application.Read (in/out: theDocument)

- B: `Read(self, theIStream: typing.BinaryIO, theFilter: PCDM_ReaderFilter | None = None, theRange: Message_ProgressRange = \1) -> CDM_Document`
- A: `Read(self, theIStream: typing.BinaryIO, theDocument: CDM_Document | None, theFilter: PCDM_ReaderFilter | None = None, theRange: Message_ProgressRange = \1) -> CDM_Document`

### ChFi3d

#### ChFi3d_Builder.SplitKPart (in/out: Intf, Intl)

- B: `SplitKPart(self, Data: ChFiDS_SurfData | None, SetData: NCollection_Sequence__Handle_ChFiDS_SurfData, Spine: ChFiDS_Spine | None, Iedge: int, S1: Adaptor3d_Surface | None, I1: Adaptor3d_TopolTool | None, S2: Adaptor3d_Surface | None, I2: Adaptor3d_TopolTool | None) -> tuple[bool, bool, bool]`
- A: `SplitKPart(self, Data: ChFiDS_SurfData | None, SetData: NCollection_Sequence__Handle_ChFiDS_SurfData, Spine: ChFiDS_Spine | None, Iedge: int, S1: Adaptor3d_Surface | None, I1: Adaptor3d_TopolTool | None, S2: Adaptor3d_Surface | None, I2: Adaptor3d_TopolTool | None, Intf: bool, Intl: bool) -> tuple[bool, bool, bool]`

#### ChFi3d_ChBuilder.PerformSurf (in/out: First, Intf, Intl, Last)

- B: `PerformSurf(self, Data: NCollection_Sequence__Handle_ChFiDS_SurfData, Guide: ChFiDS_ElSpine | None, Spine: ChFiDS_Spine | None, Choix: int, S1: BRepAdaptor_Surface | None, I1: Adaptor3d_TopolTool | None, S2: BRepAdaptor_Surface | None, I2: Adaptor3d_TopolTool | None, MaxStep: float, Fleche: float, TolGuide: float, Inside: bool, Appro: bool, Forward: bool, RecOnS1: bool, RecOnS2: bool, Soldep: math_Vector) -> tuple[bool, float, float, int, int]`
- A: `PerformSurf(self, Data: NCollection_Sequence__Handle_ChFiDS_SurfData, Guide: ChFiDS_ElSpine | None, Spine: ChFiDS_Spine | None, Choix: int, S1: BRepAdaptor_Surface | None, I1: Adaptor3d_TopolTool | None, S2: BRepAdaptor_Surface | None, I2: Adaptor3d_TopolTool | None, MaxStep: float, Fleche: float, TolGuide: float, First: float, Last: float, Inside: bool, Appro: bool, Forward: bool, RecOnS1: bool, RecOnS2: bool, Soldep: math_Vector, Intf: int, Intl: int) -> tuple[bool, float, float, int, int]`

#### ChFi3d.NextSide (in/out: Or, Or1, Or2)

- B: `NextSide_s(OrSave1: TopAbs_Orientation, OrSave2: TopAbs_Orientation, ChoixSauv: int) -> tuple[int, TopAbs_Orientation, TopAbs_Orientation]`
- A: `NextSide_s(Or1: TopAbs_Orientation, Or2: TopAbs_Orientation, OrSave1: TopAbs_Orientation, OrSave2: TopAbs_Orientation, ChoixSauv: int) -> tuple[int, TopAbs_Orientation, TopAbs_Orientation]`
- B: `NextSide_s(OrSave: TopAbs_Orientation, OrFace: TopAbs_Orientation) -> TopAbs_Orientation`
- A: `NextSide_s(Or: TopAbs_Orientation, OrSave: TopAbs_Orientation, OrFace: TopAbs_Orientation) -> TopAbs_Orientation`

#### ChFi3d_CheckSameParameter (in/out: Pcurv)

- B: `ChFi3d_CheckSameParameter(C3d: Adaptor3d_Curve | None, S: Adaptor3d_Surface | None, tol3d: float) -> tuple[bool, Geom2d_Curve, float]`
- A: `ChFi3d_CheckSameParameter(C3d: Adaptor3d_Curve | None, Pcurv: Geom2d_Curve | None, S: Adaptor3d_Surface | None, tol3d: float) -> tuple[bool, Geom2d_Curve, float]`

#### ChFi3d_ComputeArete (in/out: C3d, Pardeb, Parfin, Pcurv)

- B: `ChFi3d_ComputeArete(P1: ChFiDS_CommonPoint, UV1: gp_Pnt2d, P2: ChFiDS_CommonPoint, UV2: gp_Pnt2d, Surf: Geom_Surface | None, tol3d: float, tol2d: float, IFlag: int) -> tuple[Geom_Curve, Geom2d_Curve, float, float, float]`
- A: `ChFi3d_ComputeArete(P1: ChFiDS_CommonPoint, UV1: gp_Pnt2d, P2: ChFiDS_CommonPoint, UV2: gp_Pnt2d, Surf: Geom_Surface | None, C3d: Geom_Curve | None, Pcurv: Geom2d_Curve | None, Pardeb: float, Parfin: float, tol3d: float, tol2d: float, IFlag: int) -> tuple[Geom_Curve, Geom2d_Curve, float, float, float]`

#### ChFi3d_ComputesIntPC (in/out: UInt1, UInt2)

- B: `ChFi3d_ComputesIntPC(Fi1: ChFiDS_FaceInterference, Fi2: ChFiDS_FaceInterference, HS1: GeomAdaptor_Surface | None, HS2: GeomAdaptor_Surface | None) -> tuple[float, float]`
- A: `ChFi3d_ComputesIntPC(Fi1: ChFiDS_FaceInterference, Fi2: ChFiDS_FaceInterference, HS1: GeomAdaptor_Surface | None, HS2: GeomAdaptor_Surface | None, UInt1: float, UInt2: float) -> tuple[float, float]`
- B: `ChFi3d_ComputesIntPC(Fi1: ChFiDS_FaceInterference, Fi2: ChFiDS_FaceInterference, HS1: GeomAdaptor_Surface | None, HS2: GeomAdaptor_Surface | None, P: gp_Pnt) -> tuple[float, float]`
- A: `ChFi3d_ComputesIntPC(Fi1: ChFiDS_FaceInterference, Fi2: ChFiDS_FaceInterference, HS1: GeomAdaptor_Surface | None, HS2: GeomAdaptor_Surface | None, UInt1: float, UInt2: float, P: gp_Pnt) -> tuple[float, float]`

#### ChFi3d_IntCS (in/out: wc)

- B: `ChFi3d_IntCS(S: Adaptor3d_Surface | None, C: Adaptor3d_Curve | None, p2dS: gp_Pnt2d) -> tuple[bool, float]`
- A: `ChFi3d_IntCS(S: Adaptor3d_Surface | None, C: Adaptor3d_Curve | None, p2dS: gp_Pnt2d, wc: float) -> tuple[bool, float]`

#### ChFi3d_ReparamPcurv (in/out: Pcurv)

- B: `ChFi3d_ReparamPcurv(Uf: float, Ul: float) -> Geom2d_Curve`
- A: `ChFi3d_ReparamPcurv(Uf: float, Ul: float, Pcurv: Geom2d_Curve | None) -> Geom2d_Curve`

#### ChFi3d_SameParameter (in/out: Pcurv)

- B: `ChFi3d_SameParameter(C3d: Adaptor3d_Curve | None, S: Adaptor3d_Surface | None, tol3d: float) -> tuple[bool, Geom2d_Curve, float]`
- A: `ChFi3d_SameParameter(C3d: Adaptor3d_Curve | None, Pcurv: Geom2d_Curve | None, S: Adaptor3d_Surface | None, tol3d: float) -> tuple[bool, Geom2d_Curve, float]`
- B: `ChFi3d_SameParameter(C3d: Geom_Curve | None, S: Geom_Surface | None, Pardeb: float, Parfin: float, tol3d: float) -> tuple[bool, Geom2d_Curve, float]`
- A: `ChFi3d_SameParameter(C3d: Geom_Curve | None, Pcurv: Geom2d_Curve | None, S: Geom_Surface | None, Pardeb: float, Parfin: float, tol3d: float) -> tuple[bool, Geom2d_Curve, float]`

### ChFiKPart

#### ChFiKPart_ComputeData.Compute (in/out: Data)

- B: `Compute_s(DStr: TopOpeBRepDS_DataStructure, S1: Adaptor3d_Surface | None, S2: Adaptor3d_Surface | None, Or1: TopAbs_Orientation, Or2: TopAbs_Orientation, Sp: ChFiDS_Spine | None, Iedge: int) -> tuple[bool, ChFiDS_SurfData]`
- A: `Compute_s(DStr: TopOpeBRepDS_DataStructure, Data: ChFiDS_SurfData | None, S1: Adaptor3d_Surface | None, S2: Adaptor3d_Surface | None, Or1: TopAbs_Orientation, Or2: TopAbs_Orientation, Sp: ChFiDS_Spine | None, Iedge: int) -> tuple[bool, ChFiDS_SurfData]`

### Draft

#### Draft_Modification.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

### Geom

#### Geom_BSplineCurve.PeriodicNormalization (in/out: U)

- B: `PeriodicNormalization(self) -> float`
- A: `PeriodicNormalization(self, U: float) -> float`

#### Geom_BSplineSurface.PeriodicNormalization (in/out: U, V)

- B: `PeriodicNormalization(self) -> tuple[float, float]`
- A: `PeriodicNormalization(self, U: float, V: float) -> tuple[float, float]`

#### Geom_ConicalSurface.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

#### Geom_CylindricalSurface.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

#### Geom_OffsetSurface.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

#### Geom_Plane.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

#### Geom_RectangularTrimmedSurface.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

#### Geom_SurfaceOfLinearExtrusion.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

#### Geom_SurfaceOfRevolution.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

#### Geom_Surface.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

### Geom2d

#### Geom2d_BSplineCurve.PeriodicNormalization (in/out: U)

- B: `PeriodicNormalization(self) -> float`
- A: `PeriodicNormalization(self, U: float) -> float`

### Geom2dConvert

#### Geom2dConvert.ConcatC1 (in/out: ClosedFlag)

- B: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom2d_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom2d_BSplineCurve, bool]`
- A: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom2d_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedFlag: bool, ClosedTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom2d_BSplineCurve, bool]`
- B: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom2d_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedTolerance: float, AngularTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom2d_BSplineCurve, bool]`
- A: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom2d_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedFlag: bool, ClosedTolerance: float, AngularTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom2d_BSplineCurve, bool]`

#### Geom2dConvert.ConcatG1 (in/out: ClosedFlag)

- B: `ConcatG1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom2d_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedTolerance: float) -> tuple[NCollection_HArray1__Handle_Geom2d_BSplineCurve, bool]`
- A: `ConcatG1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom2d_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedFlag: bool, ClosedTolerance: float) -> tuple[NCollection_HArray1__Handle_Geom2d_BSplineCurve, bool]`

### Geom2dInt

#### Geom2dInt_ExactIntersectionPointOfTheIntPCurvePCurveOfGInter.Perform (in/out: NumSegOn1, NumSegOn2, ParamOnSeg1, ParamOnSeg2)

- B: `Perform(self, Poly1: Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter, Poly2: Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter) -> tuple[int, int, float, float]`
- A: `Perform(self, Poly1: Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter, Poly2: Geom2dInt_ThePolygon2dOfTheIntPCurvePCurveOfGInter, NumSegOn1: int, NumSegOn2: int, ParamOnSeg1: float, ParamOnSeg2: float) -> tuple[int, int, float, float]`

#### Geom2dInt_TheIntersectorOfTheIntConicCurveOfGInter.And_Domaine_Objet1_Intersections (in/out: NbResultats)

- B: `And_Domaine_Objet1_Intersections(self, IntCurve_IConicTool: IntCurve_IConicTool, TheParCurve: Adaptor2d_Curve2d, TheImpCurveDomain: IntRes2d_Domain, TheParCurveDomain: IntRes2d_Domain, Inter2_And_Domain2: NCollection_Array1__double, Inter1: NCollection_Array1__double, Resultat1: NCollection_Array1__double, Resultat2: NCollection_Array1__double, EpsNul: float) -> int`
- A: `And_Domaine_Objet1_Intersections(self, IntCurve_IConicTool: IntCurve_IConicTool, TheParCurve: Adaptor2d_Curve2d, TheImpCurveDomain: IntRes2d_Domain, TheParCurveDomain: IntRes2d_Domain, NbResultats: int, Inter2_And_Domain2: NCollection_Array1__double, Inter1: NCollection_Array1__double, Resultat1: NCollection_Array1__double, Resultat2: NCollection_Array1__double, EpsNul: float) -> int`

### GeomConvert

#### GeomConvert.ConcatC1 (in/out: ClosedFlag)

- B: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom_BSplineCurve, bool]`
- A: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedFlag: bool, ClosedTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom_BSplineCurve, bool]`
- B: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedTolerance: float, AngularTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom_BSplineCurve, bool]`
- A: `ConcatC1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedFlag: bool, ClosedTolerance: float, AngularTolerance: float) -> tuple[NCollection_HArray1__int, NCollection_HArray1__Handle_Geom_BSplineCurve, bool]`

#### GeomConvert.ConcatG1 (in/out: ClosedFlag)

- B: `ConcatG1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedTolerance: float) -> tuple[NCollection_HArray1__Handle_Geom_BSplineCurve, bool]`
- A: `ConcatG1_s(ArrayOfCurves: NCollection_Array1__Handle_Geom_BSplineCurve, ArrayOfToler: NCollection_Array1__double, ClosedFlag: bool, ClosedTolerance: float) -> tuple[NCollection_HArray1__Handle_Geom_BSplineCurve, bool]`

### GeomFill

#### GeomFill.GetShape (in/out: TypeConv)

- B: `GetShape_s(MaxAng: float) -> tuple[int, int, int, Convert_ParameterisationType]`
- A: `GetShape_s(MaxAng: float, TypeConv: Convert_ParameterisationType) -> tuple[int, int, int, Convert_ParameterisationType]`

### GeomInt

#### GeomInt_IntSS.BuildPCurves (in/out: C2d, Tol, theCurve2d, theTol)

- B: `BuildPCurves_s(theFirst: float, theLast: float, theUmin: float, theUmax: float, theVmin: float, theVmax: float, theSurface: Geom_Surface | None, theCurve: Geom_Curve | None) -> tuple[float, Geom2d_Curve]`
- A: `BuildPCurves_s(theFirst: float, theLast: float, theUmin: float, theUmax: float, theVmin: float, theVmax: float, theTol: float, theSurface: Geom_Surface | None, theCurve: Geom_Curve | None, theCurve2d: Geom2d_Curve | None) -> tuple[float, Geom2d_Curve]`
- B: `BuildPCurves_s(f: float, l: float, S: Geom_Surface | None, C: Geom_Curve | None) -> tuple[float, Geom2d_Curve]`
- A: `BuildPCurves_s(f: float, l: float, Tol: float, S: Geom_Surface | None, C: Geom_Curve | None, C2d: Geom2d_Curve | None) -> tuple[float, Geom2d_Curve]`

#### GeomInt_TheImpPrmSvSurfacesOfWLApprox.Compute (in/out: u1, u2, v1, v2)

- B: `Compute(self, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`
- A: `Compute(self, u1: float, v1: float, u2: float, v2: float, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`

#### GeomInt_ThePrmPrmSvSurfacesOfWLApprox.Compute (in/out: u1, u2, v1, v2)

- B: `Compute(self, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`
- A: `Compute(self, u1: float, v1: float, u2: float, v2: float, Pt: gp_Pnt, Tg: gp_Vec, Tguv1: gp_Vec2d, Tguv2: gp_Vec2d) -> tuple[bool, float, float, float, float]`

### GeomLProp

#### LProp_SurfaceUtils.IsNormalDefined (in/out: theNormStatus)

- B: `IsNormalDefined(theD1u: gp_Vec, theD1v: gp_Vec, theLinTol: float, theNormal: gp_Dir) -> tuple[bool, LProp_Status]`
- A: `IsNormalDefined(theD1u: gp_Vec, theD1v: gp_Vec, theLinTol: float, theNormal: gp_Dir, theNormStatus: LProp_Status) -> tuple[bool, LProp_Status]`

### GeomLib

#### GeomLib.SameRange (in/out: NewCurve2dPtr)

- B: `SameRange_s(Tolerance: float, Curve2dPtr: Geom2d_Curve | None, First: float, Last: float, RequestedFirst: float, RequestedLast: float) -> Geom2d_Curve`
- A: `SameRange_s(Tolerance: float, Curve2dPtr: Geom2d_Curve | None, First: float, Last: float, RequestedFirst: float, RequestedLast: float, NewCurve2dPtr: Geom2d_Curve | None) -> Geom2d_Curve`

### GeomPlate

#### GeomPlate_Surface.TransformParameters (in/out: U, V)

- B: `TransformParameters(self, T: gp_Trsf) -> tuple[float, float]`
- A: `TransformParameters(self, U: float, V: float, T: gp_Trsf) -> tuple[float, float]`

### GeomProjLib

#### GeomProjLib.Curve2d (in/out: Tolerance)

- B: `Curve2d_s(C: Geom_Curve | None, First: float, Last: float, S: Geom_Surface | None, UFirst: float, ULast: float, VFirst: float, VLast: float) -> tuple[Geom2d_Curve, float]`
- A: `Curve2d_s(C: Geom_Curve | None, First: float, Last: float, S: Geom_Surface | None, UFirst: float, ULast: float, VFirst: float, VLast: float, Tolerance: float) -> tuple[Geom2d_Curve, float]`
- B: `Curve2d_s__float(C: Geom_Curve | None, First: float, Last: float, S: Geom_Surface | None) -> tuple[Geom2d_Curve, float]`
- A: `Curve2d_s(C: Geom_Curve | None, First: float, Last: float, S: Geom_Surface | None, Tolerance: float) -> tuple[Geom2d_Curve, float]`
- B: `Curve2d_s__float(C: Geom_Curve | None, S: Geom_Surface | None, UDeb: float, UFin: float, VDeb: float, VFin: float) -> tuple[Geom2d_Curve, float]`
- A: `Curve2d_s(C: Geom_Curve | None, S: Geom_Surface | None, UDeb: float, UFin: float, VDeb: float, VFin: float, Tolerance: float) -> tuple[Geom2d_Curve, float]`

### Graphic3d

#### Graphic3d_CView.FBORelease (in/out: theFbo)

- B: `FBORelease(self) -> Standard_Transient`
- A: `FBORelease(self, theFbo: Standard_Transient | None) -> Standard_Transient`

#### Graphic3d_Camera.Interpolate (in/out: theCamera)

- B: `Interpolate_s(theStart: Graphic3d_Camera | None, theEnd: Graphic3d_Camera | None, theT: float) -> Graphic3d_Camera`
- A: `Interpolate_s(theStart: Graphic3d_Camera | None, theEnd: Graphic3d_Camera | None, theT: float, theCamera: Graphic3d_Camera | None) -> Graphic3d_Camera`

#### Graphic3d_GraphicDriver.RemoveStructure (in/out: theCStructure)

- B: `RemoveStructure(self) -> Graphic3d_CStructure`
- A: `RemoveStructure(self, theCStructure: Graphic3d_CStructure | None) -> Graphic3d_CStructure`

#### Graphic3d_Structure.computeHLR (in/out: theStructure)

- B: `computeHLR(self, theProjector: Graphic3d_Camera | None) -> Graphic3d_Structure`
- A: `computeHLR(self, theProjector: Graphic3d_Camera | None, theStructure: Graphic3d_Structure | None) -> Graphic3d_Structure`

#### Graphic3d_TransformPers.ComputeApply (in/out: theCamera)

- B: `ComputeApply(self, theViewportWidth: int, theViewportHeight: int, theAnchor: gp_Pnt | None = None) -> tuple[BVH_Mat4d, Graphic3d_Camera]`
- A: `ComputeApply(self, theCamera: Graphic3d_Camera | None, theViewportWidth: int, theViewportHeight: int, theAnchor: gp_Pnt | None = None) -> tuple[BVH_Mat4d, Graphic3d_Camera]`

### HLRAlgo

#### HLRAlgo.EnlargeMinMax (in/out: Max, Min)

- B: `EnlargeMinMax_s(tol: float) -> tuple[list[float], list[float]]`
- A: `EnlargeMinMax_s(tol: float, Min: collections.abc.Sequence[float], Max: collections.abc.Sequence[float]) -> tuple[list[float], list[float]]`

#### HLRAlgo.UpdateMinMax (in/out: Max, Min)

- B: `UpdateMinMax_s(x: float, y: float, z: float) -> tuple[list[float], list[float]]`
- A: `UpdateMinMax_s(x: float, y: float, z: float, Min: collections.abc.Sequence[float], Max: collections.abc.Sequence[float]) -> tuple[list[float], list[float]]`

### HLRBRep

#### HLRBRep_Curve.Update (in/out: TotMax, TotMin)

- B: `Update(self) -> tuple[float, list[float], list[float]]`
- A: `Update(self, TotMin: collections.abc.Sequence[float], TotMax: collections.abc.Sequence[float]) -> tuple[float, list[float], list[float]]`

#### HLRBRep_Curve.UpdateMinMax (in/out: TotMax, TotMin)

- B: `UpdateMinMax(self) -> tuple[float, list[float], list[float]]`
- A: `UpdateMinMax(self, TotMin: collections.abc.Sequence[float], TotMax: collections.abc.Sequence[float]) -> tuple[float, list[float], list[float]]`

#### HLRBRep_ExactIntersectionPointOfTheIntPCurvePCurveOfCInter.Perform (in/out: NumSegOn1, NumSegOn2, ParamOnSeg1, ParamOnSeg2)

- B: `Perform(self, Poly1: HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter, Poly2: HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter) -> tuple[int, int, float, float]`
- A: `Perform(self, Poly1: HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter, Poly2: HLRBRep_ThePolygon2dOfTheIntPCurvePCurveOfCInter, NumSegOn1: int, NumSegOn2: int, ParamOnSeg1: float, ParamOnSeg2: float) -> tuple[int, int, float, float]`

### IFSelect

#### IFSelect_TransformStandard.ApplyModifiers (in/out: newmod)

- B: `ApplyModifiers(self, G: Interface_Graph, protocol: Interface_Protocol | None, TC: Interface_CopyTool, checks: Interface_CheckIterator) -> tuple[bool, Interface_InterfaceModel]`
- A: `ApplyModifiers(self, G: Interface_Graph, protocol: Interface_Protocol | None, TC: Interface_CopyTool, checks: Interface_CheckIterator, newmod: Interface_InterfaceModel | None) -> tuple[bool, Interface_InterfaceModel]`

#### IFSelect_WorkLibrary.ReadFile (in/out: model)

- B: `ReadFile(self, name: str, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`
- A: `ReadFile(self, name: str, model: Interface_InterfaceModel | None, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`

#### IFSelect_WorkLibrary.ReadStream (in/out: model)

- B: `ReadStream(self, theName: str, theIStream: typing.TextIO | typing.BinaryIO, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`
- A: `ReadStream(self, theName: str, theIStream: typing.TextIO | typing.BinaryIO, model: Interface_InterfaceModel | None, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`

### IGESAppli

#### IGESAppli_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolDrilledHole.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_DrilledHole | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_DrilledHole | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolElementResults.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_ElementResults | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_ElementResults | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolFlow.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_Flow | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_Flow | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolLevelFunction.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_LevelFunction | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_LevelFunction | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolLineWidening.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_LineWidening | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_LineWidening | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolNodalConstraint.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_NodalConstraint | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_NodalConstraint | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolNodalResults.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_NodalResults | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_NodalResults | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolNode.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_Node | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_Node | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolPWBDrilledHole.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_PWBDrilledHole | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_PWBDrilledHole | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolPartNumber.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_PartNumber | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_PartNumber | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolPinNumber.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_PinNumber | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_PinNumber | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolPipingFlow.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_PipingFlow | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_PipingFlow | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolReferenceDesignator.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_ReferenceDesignator | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_ReferenceDesignator | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESAppli_ToolRegionRestriction.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESAppli_RegionRestriction | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESAppli_RegionRestriction | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESBasic

#### IGESBasic_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESBasic_ToolAssocGroupType.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESBasic_AssocGroupType | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESBasic_AssocGroupType | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESBasic_ToolExternalRefFileName.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESBasic_ExternalRefFileName | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESBasic_ExternalRefFileName | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESBasic_ToolHierarchy.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESBasic_Hierarchy | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESBasic_Hierarchy | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESBasic_ToolName.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESBasic_Name | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESBasic_Name | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESBasic_ToolOrderedGroupWithoutBackP.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESBasic_OrderedGroupWithoutBackP | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESBasic_OrderedGroupWithoutBackP | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESBasic_ToolOrderedGroup.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESBasic_OrderedGroup | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESBasic_OrderedGroup | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESBasic_ToolSingleParent.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESBasic_SingleParent | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESBasic_SingleParent | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESData

#### IGESData_DefaultGeneral.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESData_DirChecker.Check (in/out: ach)

- B: `Check(self, ent: IGESData_IGESEntity | None) -> Interface_Check`
- A: `Check(self, ach: Interface_Check | None, ent: IGESData_IGESEntity | None) -> Interface_Check`

#### IGESData_DirChecker.CheckTypeAndForm (in/out: ach)

- B: `CheckTypeAndForm(self, ent: IGESData_IGESEntity | None) -> Interface_Check`
- A: `CheckTypeAndForm(self, ach: Interface_Check | None, ent: IGESData_IGESEntity | None) -> Interface_Check`

#### IGESData_GeneralModule.CheckCase (in/out: ach)

- B: `CheckCase(self, CN: int, ent: Standard_Transient | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `CheckCase(self, CN: int, ent: Standard_Transient | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESData_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESData_GlobalSection.Init (in/out: ach)

- B: `Init(self, params: Interface_ParamSet | None) -> Interface_Check`
- A: `Init(self, params: Interface_ParamSet | None, ach: Interface_Check | None) -> Interface_Check`

#### IGESData_IGESModel.VerifyCheck (in/out: ach)

- B: `VerifyCheck(self) -> Interface_Check`
- A: `VerifyCheck(self, ach: Interface_Check | None) -> Interface_Check`

#### IGESData_IGESReaderTool.AnalyseRecord (in/out: acheck)

- B: `AnalyseRecord(self, num: int, anent: Standard_Transient | None) -> tuple[bool, Interface_Check]`
- A: `AnalyseRecord(self, num: int, anent: Standard_Transient | None, acheck: Interface_Check | None) -> tuple[bool, Interface_Check]`

#### IGESData_IGESReaderTool.ReadDir (in/out: ach)

- B: `ReadDir(self, ent: IGESData_IGESEntity | None, IR: IGESData_IGESReaderData | None, DP: IGESData_DirPart) -> Interface_Check`
- A: `ReadDir(self, ent: IGESData_IGESEntity | None, IR: IGESData_IGESReaderData | None, DP: IGESData_DirPart, ach: Interface_Check | None) -> Interface_Check`

#### IGESData_ReadWriteModule.Read (in/out: ach)

- B: `Read(self, CN: int, data: Interface_FileReaderData | None, num: int, ent: Standard_Transient | None) -> Interface_Check`
- A: `Read(self, CN: int, data: Interface_FileReaderData | None, num: int, ach: Interface_Check | None, ent: Standard_Transient | None) -> Interface_Check`

#### IGESData_UndefinedEntity.ReadDir (in/out: ach)

- B: `ReadDir(self, IR: IGESData_IGESReaderData | None, DP: IGESData_DirPart) -> tuple[bool, Interface_Check]`
- A: `ReadDir(self, IR: IGESData_IGESReaderData | None, DP: IGESData_DirPart, ach: Interface_Check | None) -> tuple[bool, Interface_Check]`

### IGESDefs

#### IGESDefs_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDefs_ToolAttributeDef.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDefs_AttributeDef | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDefs_AttributeDef | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDefs_ToolAttributeTable.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDefs_AttributeTable | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDefs_AttributeTable | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDefs_ToolGenericData.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDefs_GenericData | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDefs_GenericData | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESDimen

#### IGESDimen_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolBasicDimension.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_BasicDimension | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_BasicDimension | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolCenterLine.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_CenterLine | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_CenterLine | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolCurveDimension.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_CurveDimension | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_CurveDimension | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolDimensionDisplayData.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_DimensionDisplayData | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_DimensionDisplayData | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolDimensionTolerance.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_DimensionTolerance | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_DimensionTolerance | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolDimensionUnits.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_DimensionUnits | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_DimensionUnits | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolDimensionedGeometry.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_DimensionedGeometry | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_DimensionedGeometry | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolGeneralNote.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_GeneralNote | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_GeneralNote | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolGeneralSymbol.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_GeneralSymbol | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_GeneralSymbol | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolNewDimensionedGeometry.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_NewDimensionedGeometry | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_NewDimensionedGeometry | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolNewGeneralNote.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_NewGeneralNote | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_NewGeneralNote | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolOrdinateDimension.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_OrdinateDimension | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_OrdinateDimension | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolRadiusDimension.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_RadiusDimension | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_RadiusDimension | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolSection.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_Section | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_Section | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDimen_ToolWitnessLine.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDimen_WitnessLine | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDimen_WitnessLine | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESDraw

#### IGESDraw_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolConnectPoint.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_ConnectPoint | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_ConnectPoint | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolDrawingWithRotation.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_DrawingWithRotation | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_DrawingWithRotation | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolDrawing.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_Drawing | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_Drawing | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolNetworkSubfigureDef.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_NetworkSubfigureDef | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_NetworkSubfigureDef | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolNetworkSubfigure.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_NetworkSubfigure | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_NetworkSubfigure | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolPerspectiveView.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_PerspectiveView | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_PerspectiveView | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolPlanar.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_Planar | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_Planar | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolViewsVisibleWithAttr.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_ViewsVisibleWithAttr | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_ViewsVisibleWithAttr | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolViewsVisible.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_ViewsVisible | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_ViewsVisible | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESDraw_ToolView.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESDraw_View | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESDraw_View | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESGeom

#### IGESGeom_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolBSplineCurve.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_BSplineCurve | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_BSplineCurve | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolBSplineSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_BSplineSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_BSplineSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolBoundary.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_Boundary | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_Boundary | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolBoundedSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_BoundedSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_BoundedSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolConicArc.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_ConicArc | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_ConicArc | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolCopiousData.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_CopiousData | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_CopiousData | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolCurveOnSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_CurveOnSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_CurveOnSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolDirection.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_Direction | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_Direction | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolFlash.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_Flash | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_Flash | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolOffsetCurve.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_OffsetCurve | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_OffsetCurve | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolPlane.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_Plane | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_Plane | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolSplineCurve.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_SplineCurve | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_SplineCurve | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolSplineSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_SplineSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_SplineSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolTransformationMatrix.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_TransformationMatrix | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_TransformationMatrix | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGeom_ToolTrimmedSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGeom_TrimmedSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGeom_TrimmedSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESGraph

#### IGESGraph_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolDrawingSize.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_DrawingSize | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_DrawingSize | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolDrawingUnits.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_DrawingUnits | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_DrawingUnits | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolHighLight.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_HighLight | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_HighLight | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolIntercharacterSpacing.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_IntercharacterSpacing | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_IntercharacterSpacing | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolLineFontDefPattern.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_LineFontDefPattern | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_LineFontDefPattern | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolLineFontDefTemplate.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_LineFontDefTemplate | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_LineFontDefTemplate | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolLineFontPredefined.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_LineFontPredefined | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_LineFontPredefined | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolNominalSize.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_NominalSize | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_NominalSize | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolPick.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_Pick | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_Pick | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESGraph_ToolUniformRectGrid.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESGraph_UniformRectGrid | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESGraph_UniformRectGrid | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESSelect

#### IGESSelect_WorkLibrary.ReadFile (in/out: model)

- B: `ReadFile(self, name: str, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`
- A: `ReadFile(self, name: str, model: Interface_InterfaceModel | None, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`

### IGESSolid

#### IGESSolid_GeneralModule.OwnCheckCase (in/out: ach)

- B: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheckCase(self, CN: int, ent: IGESData_IGESEntity | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolBlock.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Block | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Block | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolBooleanTree.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_BooleanTree | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_BooleanTree | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolConeFrustum.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_ConeFrustum | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_ConeFrustum | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolConicalSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_ConicalSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_ConicalSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolCylinder.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Cylinder | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Cylinder | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolCylindricalSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_CylindricalSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_CylindricalSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolEdgeList.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_EdgeList | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_EdgeList | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolEllipsoid.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Ellipsoid | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Ellipsoid | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolFace.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Face | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Face | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolLoop.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Loop | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Loop | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolPlaneSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_PlaneSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_PlaneSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolRightAngularWedge.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_RightAngularWedge | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_RightAngularWedge | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolShell.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Shell | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Shell | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolSolidOfLinearExtrusion.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_SolidOfLinearExtrusion | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_SolidOfLinearExtrusion | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolSolidOfRevolution.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_SolidOfRevolution | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_SolidOfRevolution | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolSphere.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Sphere | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Sphere | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolSphericalSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_SphericalSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_SphericalSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolToroidalSurface.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_ToroidalSurface | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_ToroidalSurface | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolTorus.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_Torus | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_Torus | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### IGESSolid_ToolVertexList.OwnCheck (in/out: ach)

- B: `OwnCheck(self, ent: IGESSolid_VertexList | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `OwnCheck(self, ent: IGESSolid_VertexList | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

### IGESToBRep

#### IGESToBRep_IGESBoundary.Transfer (in/out: okCurve, okCurve2d, okCurve3d)

- B: `Transfer(self, curve3d: IGESData_IGESEntity | None, toreverse3d: bool, curves2d: NCollection_HArray1__Handle_IGESData_IGESEntity | None, number: int) -> tuple[bool, bool, bool, bool]`
- A: `Transfer(self, okCurve: bool, okCurve3d: bool, okCurve2d: bool, curve3d: IGESData_IGESEntity | None, toreverse3d: bool, curves2d: NCollection_HArray1__Handle_IGESData_IGESEntity | None, number: int) -> tuple[bool, bool, bool, bool]`
- B: `Transfer(self, curve3d: ShapeExtend_WireData | None, curves2d: NCollection_HArray1__Handle_IGESData_IGESEntity | None, toreverse2d: bool, number: int) -> tuple[bool, bool, bool, bool, ShapeExtend_WireData]`
- A: `Transfer(self, okCurve: bool, okCurve3d: bool, okCurve2d: bool, curve3d: ShapeExtend_WireData | None, curves2d: NCollection_HArray1__Handle_IGESData_IGESEntity | None, toreverse2d: bool, number: int) -> tuple[bool, bool, bool, bool, ShapeExtend_WireData]`

#### IGESToBRep.IGESCurveToSequenceOfIGESCurve (in/out: sequence)

- B: `IGESCurveToSequenceOfIGESCurve_s(curve: IGESData_IGESEntity | None) -> tuple[int, NCollection_HSequence__Handle_Standard_Transient]`
- A: `IGESCurveToSequenceOfIGESCurve_s(curve: IGESData_IGESEntity | None, sequence: NCollection_HSequence__Handle_Standard_Transient | None) -> tuple[int, NCollection_HSequence__Handle_Standard_Transient]`

### IntAna

#### IntAna_Quadric.NewCoefficients (in/out: xCCte, xCX, xCXX, xCXY, xCXZ, xCY, xCYY, xCYZ, xCZ, xCZZ)

- B: `NewCoefficients(self, Axis: gp_Ax3) -> tuple[float, float, float, float, float, float, float, float, float, float]`
- A: `NewCoefficients(self, xCXX: float, xCYY: float, xCZZ: float, xCXY: float, xCXZ: float, xCYZ: float, xCX: float, xCY: float, xCZ: float, xCCte: float, Axis: gp_Ax3) -> tuple[float, float, float, float, float, float, float, float, float, float]`

### IntAna2d

#### IntAna2d_Conic.NewCoefficients (in/out: A, B, C, D, E, F)

- B: `NewCoefficients(self, Axis: gp_Ax2d) -> tuple[float, float, float, float, float, float]`
- A: `NewCoefficients(self, A: float, B: float, C: float, D: float, E: float, F: float, Axis: gp_Ax2d) -> tuple[float, float, float, float, float, float]`

#### Coord_Ancien_Repere (in/out: Ancien_X, Ancien_Y)

- B: `Coord_Ancien_Repere(Axe_Nouveau_Repere: gp_Ax2d) -> tuple[float, float]`
- A: `Coord_Ancien_Repere(Ancien_X: float, Ancien_Y: float, Axe_Nouveau_Repere: gp_Ax2d) -> tuple[float, float]`

#### Traitement_Points_Confondus (in/out: nb_pts)

- B: `Traitement_Points_Confondus(pts: IntAna2d_IntPoint | None) -> int`
- A: `Traitement_Points_Confondus(nb_pts: int, pts: IntAna2d_IntPoint | None) -> int`

### IntCurve

#### IntCurve_IntImpConicParConic.And_Domaine_Objet1_Intersections (in/out: NbResultats)

- B: `And_Domaine_Objet1_Intersections(self, TheImpTool: IntCurve_IConicTool, TheParCurve: IntCurve_PConic, TheImpCurveDomain: IntRes2d_Domain, TheParCurveDomain: IntRes2d_Domain, Inter2_And_Domain2: NCollection_Array1__double, Inter1: NCollection_Array1__double, Resultat1: NCollection_Array1__double, Resultat2: NCollection_Array1__double, EpsNul: float) -> int`
- A: `And_Domaine_Objet1_Intersections(self, TheImpTool: IntCurve_IConicTool, TheParCurve: IntCurve_PConic, TheImpCurveDomain: IntRes2d_Domain, TheParCurveDomain: IntRes2d_Domain, NbResultats: int, Inter2_And_Domain2: NCollection_Array1__double, Inter1: NCollection_Array1__double, Resultat1: NCollection_Array1__double, Resultat2: NCollection_Array1__double, EpsNul: float) -> int`

### IntImpParGen

#### IntImpParGen.NormalizeOnDomain (in/out: Par1)

- B: `NormalizeOnDomain_s(Dom1: IntRes2d_Domain) -> tuple[float, float]`
- A: `NormalizeOnDomain_s(Par1: float, Dom1: IntRes2d_Domain) -> tuple[float, float]`

#### NormalizeOnDomain (in/out: arg0)

- B: `NormalizeOnDomain(arg1: IntRes2d_Domain) -> tuple[float, float]`
- A: `NormalizeOnDomain(arg0: float, arg1: IntRes2d_Domain) -> tuple[float, float]`

### IntPatch

#### IntPatch_PrmPrmIntersection_T3Bits.And (in/out: indiceprecedent)

- B: `And(self, Oth: IntPatch_PrmPrmIntersection_T3Bits) -> tuple[int, int]`
- A: `And(self, Oth: IntPatch_PrmPrmIntersection_T3Bits, indiceprecedent: int) -> tuple[int, int]`

#### IntPatch_PrmPrmIntersection.PointDepart (in/out: LineOn2S)

- B: `PointDepart(self, S1: Adaptor3d_Surface | None, SU1: int, SV1: int, S2: Adaptor3d_Surface | None, SU2: int, SV2: int) -> IntSurf_LineOn2S`
- A: `PointDepart(self, LineOn2S: IntSurf_LineOn2S | None, S1: Adaptor3d_Surface | None, SU1: int, SV1: int, S2: Adaptor3d_Surface | None, SU2: int, SV2: int) -> IntSurf_LineOn2S`

### IntWalk

#### IntWalk_PWalking.RepartirOuDiviser (in/out: Arrive, ChoixIso, DejaReparti)

- B: `RepartirOuDiviser(self) -> tuple[bool, IntImp_ConstIsoparametric, bool]`
- A: `RepartirOuDiviser(self, DejaReparti: bool, ChoixIso: IntImp_ConstIsoparametric, Arrive: bool) -> tuple[bool, IntImp_ConstIsoparametric, bool]`

### Interface

#### Interface_CheckTool.FillCheck (in/out: ach)

- B: `FillCheck(self, ent: Standard_Transient | None, sh: Interface_ShareTool) -> Interface_Check`
- A: `FillCheck(self, ent: Standard_Transient | None, sh: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### Interface_FileReaderTool.AnalyseRecord (in/out: acheck)

- B: `AnalyseRecord(self, num: int, anent: Standard_Transient | None) -> tuple[bool, Interface_Check]`
- A: `AnalyseRecord(self, num: int, anent: Standard_Transient | None, acheck: Interface_Check | None) -> tuple[bool, Interface_Check]`

#### Interface_GeneralModule.CheckCase (in/out: ach)

- B: `CheckCase(self, CN: int, ent: Standard_Transient | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `CheckCase(self, CN: int, ent: Standard_Transient | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### Interface_InterfaceModel.VerifyCheck (in/out: ach)

- B: `VerifyCheck(self) -> Interface_Check`
- A: `VerifyCheck(self, ach: Interface_Check | None) -> Interface_Check`

#### Interface_MSG.NDate (in/out: dd, hh, mm, mn, ss, yy)

- B: `NDate_s(text: str) -> tuple[bool, int, int, int, int, int, int]`
- A: `NDate_s(text: str, yy: int, mm: int, dd: int, hh: int, mn: int, ss: int) -> tuple[bool, int, int, int, int, int, int]`

#### Interface_ReaderModule.Read (in/out: ach)

- B: `Read(self, casenum: int, data: Interface_FileReaderData | None, num: int, ent: Standard_Transient | None) -> Interface_Check`
- A: `Read(self, casenum: int, data: Interface_FileReaderData | None, num: int, ach: Interface_Check | None, ent: Standard_Transient | None) -> Interface_Check`

### Law

#### Law_BSpline.PeriodicNormalization (in/out: U)

- B: `PeriodicNormalization(self) -> float`
- A: `PeriodicNormalization(self, U: float) -> float`

### MathUtils

#### MathUtils.Domain2D.Clamp (in/out: theU, theV)

- B: `Clamp(self) -> tuple[float, float]`
- A: `Clamp(self, theU: float, theV: float) -> tuple[float, float]`

### MeshVS

#### MeshVS_MeshPrsBuilder.HowManyPrimitives (in/out: Bounds, Vertices)

- B: `HowManyPrimitives_s(Topo: NCollection_HArray1__NCollection_Sequence__int | None, AsPolygons: bool, IsSelect: bool, NbNodes: int) -> tuple[int, int]`
- A: `HowManyPrimitives_s(Topo: NCollection_HArray1__NCollection_Sequence__int | None, AsPolygons: bool, IsSelect: bool, NbNodes: int, Vertices: int, Bounds: int) -> tuple[int, int]`

### OSD

#### OSD_Protection.Add (in/out: aProt)

- B: `Add(self, aRight: OSD_SingleProtection) -> OSD_SingleProtection`
- A: `Add(self, aProt: OSD_SingleProtection, aRight: OSD_SingleProtection) -> OSD_SingleProtection`

#### OSD_Protection.Sub (in/out: aProt)

- B: `Sub(self, aRight: OSD_SingleProtection) -> OSD_SingleProtection`
- A: `Sub(self, aProt: OSD_SingleProtection, aRight: OSD_SingleProtection) -> OSD_SingleProtection`

### OpenGl

#### OpenGl_FrameStats.IsFrameUpdated (in/out: thePrev)

- B: `IsFrameUpdated(self) -> tuple[bool, OpenGl_FrameStats]`
- A: `IsFrameUpdated(self, thePrev: OpenGl_FrameStats | None) -> tuple[bool, OpenGl_FrameStats]`

#### OpenGl_GraphicDriver.RemoveStructure (in/out: theCStructure)

- B: `RemoveStructure(self) -> Graphic3d_CStructure`
- A: `RemoveStructure(self, theCStructure: Graphic3d_CStructure | None) -> Graphic3d_CStructure`

#### OpenGl_ShaderManager.Unregister (in/out: theProgram)

- B: `Unregister(self, theShareKey: TCollection_AsciiString) -> OpenGl_ShaderProgram`
- A: `Unregister(self, theShareKey: TCollection_AsciiString, theProgram: OpenGl_ShaderProgram | None) -> OpenGl_ShaderProgram`

#### OpenGl_View.FBORelease (in/out: theFbo)

- B: `FBORelease(self) -> Standard_Transient`
- A: `FBORelease(self, theFbo: Standard_Transient | None) -> Standard_Transient`

#### OpenGl_Workspace.FBORelease (in/out: theFbo)

- B: `FBORelease(self) -> OpenGl_FrameBuffer`
- A: `FBORelease(self, theFbo: OpenGl_FrameBuffer | None) -> OpenGl_FrameBuffer`

### PCDM

#### PCDM_ReadWriter.FileFormat (in/out: theData)

- B: `FileFormat_s(theIStream: typing.BinaryIO) -> tuple[TCollection_ExtendedString, Storage_Data]`
- A: `FileFormat_s(theIStream: typing.BinaryIO, theData: Storage_Data | None) -> tuple[TCollection_ExtendedString, Storage_Data]`

### Prs3d

#### Prs3d_ToolQuadric.FillArray (in/out: theArray)

- B: `FillArray__Graphic3d_ArrayOfTriangles(self, theTrsf: gp_Trsf) -> Graphic3d_ArrayOfTriangles`
- A: `FillArray(self, theArray: Graphic3d_ArrayOfTriangles | None, theTrsf: gp_Trsf) -> Graphic3d_ArrayOfTriangles`
- B: `FillArray__Graphic3d_ArrayOfTriangles__Poly_Triangulation(self, theTrsf: gp_Trsf) -> tuple[Graphic3d_ArrayOfTriangles, Poly_Triangulation]`
- A: `FillArray(self, theTrsf: gp_Trsf) -> tuple[Graphic3d_ArrayOfTriangles, Poly_Triangulation]`

### PrsDim

#### PrsDim_EqualDistanceRelation.ComputeOneEdgeOneVertexLength (in/out: SymbolPrs)

- B: `ComputeOneEdgeOneVertexLength_s(aPresentation: Graphic3d_Structure | None, aDrawer: Prs3d_Drawer | None, ArrowSize: float, FirstShape: TopoDS_Shape, SecondShape: TopoDS_Shape, Plane: Geom_Plane | None, AutomaticPos: bool, IsSetBndBox: bool, BndBox: Bnd_Box, Position: gp_Pnt, FirstAttach: gp_Pnt, SecondAttach: gp_Pnt, FirstExtreme: gp_Pnt, SecondExtreme: gp_Pnt) -> DsgPrs_ArrowSide`
- A: `ComputeOneEdgeOneVertexLength_s(aPresentation: Graphic3d_Structure | None, aDrawer: Prs3d_Drawer | None, ArrowSize: float, FirstShape: TopoDS_Shape, SecondShape: TopoDS_Shape, Plane: Geom_Plane | None, AutomaticPos: bool, IsSetBndBox: bool, BndBox: Bnd_Box, Position: gp_Pnt, FirstAttach: gp_Pnt, SecondAttach: gp_Pnt, FirstExtreme: gp_Pnt, SecondExtreme: gp_Pnt, SymbolPrs: DsgPrs_ArrowSide) -> DsgPrs_ArrowSide`

#### PrsDim_EqualDistanceRelation.ComputeTwoEdgesLength (in/out: SymbolPrs)

- B: `ComputeTwoEdgesLength_s(aPresentation: Graphic3d_Structure | None, aDrawer: Prs3d_Drawer | None, ArrowSize: float, FirstEdge: TopoDS_Edge, SecondEdge: TopoDS_Edge, Plane: Geom_Plane | None, AutomaticPos: bool, IsSetBndBox: bool, BndBox: Bnd_Box, Position: gp_Pnt, FirstAttach: gp_Pnt, SecondAttach: gp_Pnt, FirstExtreme: gp_Pnt, SecondExtreme: gp_Pnt) -> DsgPrs_ArrowSide`
- A: `ComputeTwoEdgesLength_s(aPresentation: Graphic3d_Structure | None, aDrawer: Prs3d_Drawer | None, ArrowSize: float, FirstEdge: TopoDS_Edge, SecondEdge: TopoDS_Edge, Plane: Geom_Plane | None, AutomaticPos: bool, IsSetBndBox: bool, BndBox: Bnd_Box, Position: gp_Pnt, FirstAttach: gp_Pnt, SecondAttach: gp_Pnt, FirstExtreme: gp_Pnt, SecondExtreme: gp_Pnt, SymbolPrs: DsgPrs_ArrowSide) -> DsgPrs_ArrowSide`

#### PrsDim_EqualDistanceRelation.ComputeTwoVerticesLength (in/out: SymbolPrs)

- B: `ComputeTwoVerticesLength_s(aPresentation: Graphic3d_Structure | None, aDrawer: Prs3d_Drawer | None, ArrowSize: float, FirstVertex: TopoDS_Vertex, SecondVertex: TopoDS_Vertex, Plane: Geom_Plane | None, AutomaticPos: bool, IsSetBndBox: bool, BndBox: Bnd_Box, TypeDist: PrsDim_TypeOfDist, Position: gp_Pnt, FirstAttach: gp_Pnt, SecondAttach: gp_Pnt, FirstExtreme: gp_Pnt, SecondExtreme: gp_Pnt) -> DsgPrs_ArrowSide`
- A: `ComputeTwoVerticesLength_s(aPresentation: Graphic3d_Structure | None, aDrawer: Prs3d_Drawer | None, ArrowSize: float, FirstVertex: TopoDS_Vertex, SecondVertex: TopoDS_Vertex, Plane: Geom_Plane | None, AutomaticPos: bool, IsSetBndBox: bool, BndBox: Bnd_Box, TypeDist: PrsDim_TypeOfDist, Position: gp_Pnt, FirstAttach: gp_Pnt, SecondAttach: gp_Pnt, FirstExtreme: gp_Pnt, SecondExtreme: gp_Pnt, SymbolPrs: DsgPrs_ArrowSide) -> DsgPrs_ArrowSide`

#### PrsDim.ComputeGeomCurve (in/out: aCurve)

- B: `ComputeGeomCurve_s(first1: float, last1: float, FirstPnt1: gp_Pnt, LastPnt1: gp_Pnt, aPlane: Geom_Plane | None) -> tuple[bool, Geom_Curve, bool]`
- A: `ComputeGeomCurve_s(aCurve: Geom_Curve | None, first1: float, last1: float, FirstPnt1: gp_Pnt, LastPnt1: gp_Pnt, aPlane: Geom_Plane | None) -> tuple[bool, Geom_Curve, bool]`

#### PrsDim.InitLengthBetweenCurvilinearFaces (in/out: theFirstSurf, theSecondSurf)

- B: `InitLengthBetweenCurvilinearFaces_s(theFirstFace: TopoDS_Face, theSecondFace: TopoDS_Face, theFirstAttach: gp_Pnt, theSecondAttach: gp_Pnt, theDirOnPlane: gp_Dir) -> tuple[Geom_Surface, Geom_Surface]`
- A: `InitLengthBetweenCurvilinearFaces_s(theFirstFace: TopoDS_Face, theSecondFace: TopoDS_Face, theFirstSurf: Geom_Surface | None, theSecondSurf: Geom_Surface | None, theFirstAttach: gp_Pnt, theSecondAttach: gp_Pnt, theDirOnPlane: gp_Dir) -> tuple[Geom_Surface, Geom_Surface]`

### RWGltf

#### RWGltf_GltfMaterialMap.AddImages (in/out: theIsStarted)

- B: `AddImages(self, theWriter: RWGltf_GltfOStreamWriter | None, theStyle: XCAFPrs_Style) -> bool`
- A: `AddImages(self, theWriter: RWGltf_GltfOStreamWriter | None, theStyle: XCAFPrs_Style, theIsStarted: bool) -> bool`

#### RWGltf_GltfMaterialMap.AddMaterial (in/out: theIsStarted)

- B: `AddMaterial(self, theWriter: RWGltf_GltfOStreamWriter | None, theStyle: XCAFPrs_Style) -> bool`
- A: `AddMaterial(self, theWriter: RWGltf_GltfOStreamWriter | None, theStyle: XCAFPrs_Style, theIsStarted: bool) -> bool`

#### RWGltf_GltfMaterialMap.AddTextures (in/out: theIsStarted)

- B: `AddTextures(self, theWriter: RWGltf_GltfOStreamWriter | None, theStyle: XCAFPrs_Style) -> bool`
- A: `AddTextures(self, theWriter: RWGltf_GltfOStreamWriter | None, theStyle: XCAFPrs_Style, theIsStarted: bool) -> bool`

#### RWGltf_GltfMaterialMap.FlushGlbBufferViews (in/out: theBuffViewId)

- B: `FlushGlbBufferViews(self, theWriter: RWGltf_GltfOStreamWriter | None, theBinDataBufferId: int) -> int`
- A: `FlushGlbBufferViews(self, theWriter: RWGltf_GltfOStreamWriter | None, theBinDataBufferId: int, theBuffViewId: int) -> int`

### RWHeaderSection

#### RWHeaderSection_GeneralModule.CheckCase (in/out: ach)

- B: `CheckCase(self, CN: int, ent: Standard_Transient | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `CheckCase(self, CN: int, ent: Standard_Transient | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### RWHeaderSection_RWFileDescription.ReadStep (in/out: ach)

- B: `ReadStep(self, data: StepData_StepReaderData | None, num: int, ent: HeaderSection_FileDescription | None) -> Interface_Check`
- A: `ReadStep(self, data: StepData_StepReaderData | None, num: int, ach: Interface_Check | None, ent: HeaderSection_FileDescription | None) -> Interface_Check`

#### RWHeaderSection_RWFileName.ReadStep (in/out: ach)

- B: `ReadStep(self, data: StepData_StepReaderData | None, num: int, ent: HeaderSection_FileName | None) -> Interface_Check`
- A: `ReadStep(self, data: StepData_StepReaderData | None, num: int, ach: Interface_Check | None, ent: HeaderSection_FileName | None) -> Interface_Check`

#### RWHeaderSection_RWFileSchema.ReadStep (in/out: ach)

- B: `ReadStep(self, data: StepData_StepReaderData | None, num: int, ent: HeaderSection_FileSchema | None) -> Interface_Check`
- A: `ReadStep(self, data: StepData_StepReaderData | None, num: int, ach: Interface_Check | None, ent: HeaderSection_FileSchema | None) -> Interface_Check`

#### RWHeaderSection_ReadWriteModule.ReadStep (in/out: ach)

- B: `ReadStep(self, CN: int, data: StepData_StepReaderData | None, num: int, ent: Standard_Transient | None) -> Interface_Check`
- A: `ReadStep(self, CN: int, data: StepData_StepReaderData | None, num: int, ach: Interface_Check | None, ent: Standard_Transient | None) -> Interface_Check`

### STEPConstruct

#### STEPConstruct_Styles.CreateMDGPR (in/out: MDGPR, theStepModel)

- B: `CreateMDGPR(self, Context: StepRepr_RepresentationContext | None) -> tuple[bool, StepVisual_MechanicalDesignGeometricPresentationRepresentation, StepData_StepModel]`
- A: `CreateMDGPR(self, Context: StepRepr_RepresentationContext | None, MDGPR: StepVisual_MechanicalDesignGeometricPresentationRepresentation | None, theStepModel: StepData_StepModel | None) -> tuple[bool, StepVisual_MechanicalDesignGeometricPresentationRepresentation, StepData_StepModel]`

#### STEPConstruct_Styles.LoadInvisStyles (in/out: InvSyles)

- B: `LoadInvisStyles(self) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`
- A: `LoadInvisStyles(self, InvSyles: NCollection_HSequence__Handle_Standard_Transient | None) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`

### ShapeAnalysis

#### ShapeAnalysis_Curve.ValidateRange (in/out: First, Last)

- B: `ValidateRange(self, Crv: Geom_Curve | None, prec: float) -> tuple[bool, float, float]`
- A: `ValidateRange(self, Crv: Geom_Curve | None, First: float, Last: float, prec: float) -> tuple[bool, float, float]`

#### ShapeAnalysis_Edge.CheckOverlapping (in/out: theTolOverlap)

- B: `CheckOverlapping(self, theEdge1: TopoDS_Edge, theEdge2: TopoDS_Edge, theDomainDist: float = 0.0) -> tuple[bool, float]`
- A: `CheckOverlapping(self, theEdge1: TopoDS_Edge, theEdge2: TopoDS_Edge, theTolOverlap: float, theDomainDist: float = 0.0) -> tuple[bool, float]`

#### ShapeAnalysis_FreeBoundsProperties.CheckNotches (in/out: fbData)

- B: `CheckNotches__ShapeAnalysis_FreeBoundData(self, prec: float = 0.0) -> tuple[bool, ShapeAnalysis_FreeBoundData]`
- A: `CheckNotches(self, fbData: ShapeAnalysis_FreeBoundData | None, prec: float = 0.0) -> tuple[bool, ShapeAnalysis_FreeBoundData]`

#### ShapeAnalysis_FreeBoundsProperties.FillProperties (in/out: fbData)

- B: `FillProperties(self, prec: float = 0.0) -> tuple[bool, ShapeAnalysis_FreeBoundData]`
- A: `FillProperties(self, fbData: ShapeAnalysis_FreeBoundData | None, prec: float = 0.0) -> tuple[bool, ShapeAnalysis_FreeBoundData]`

#### ShapeAnalysis_Surface.UVFromIso (in/out: U, V)

- B: `UVFromIso(self, P3D: gp_Pnt, preci: float) -> tuple[float, float, float]`
- A: `UVFromIso(self, P3D: gp_Pnt, preci: float, U: float, V: float) -> tuple[float, float, float]`

### ShapeBuild

#### ShapeBuild_Edge.TransformPCurve (in/out: aFirst, aLast)

- B: `TransformPCurve(self, pcurve: Geom2d_Curve | None, trans: gp_Trsf2d, uFact: float) -> tuple[Geom2d_Curve, float, float]`
- A: `TransformPCurve(self, pcurve: Geom2d_Curve | None, trans: gp_Trsf2d, uFact: float, aFirst: float, aLast: float) -> tuple[Geom2d_Curve, float, float]`

### ShapeConstruct

#### ShapeConstruct_Curve.FixKnots (in/out: knots)

- B: `FixKnots_s() -> tuple[bool, NCollection_HArray1__double]`
- A: `FixKnots_s(knots: NCollection_HArray1__double | None) -> tuple[bool, NCollection_HArray1__double]`

### ShapeCustom

#### ShapeCustom_BSplineRestriction.ConvertCurve (in/out: C, TolCur)

- B: `ConvertCurve(self, aCurve: Geom_Curve | None, IsConvert: bool, First: float, Last: float, IsOf: bool = True) -> tuple[bool, Geom_Curve, float]`
- A: `ConvertCurve(self, aCurve: Geom_Curve | None, C: Geom_Curve | None, IsConvert: bool, First: float, Last: float, TolCur: float, IsOf: bool = True) -> tuple[bool, Geom_Curve, float]`

#### ShapeCustom_BSplineRestriction.ConvertCurve2d (in/out: C, TolCur)

- B: `ConvertCurve2d(self, aCurve: Geom2d_Curve | None, IsConvert: bool, First: float, Last: float, IsOf: bool = True) -> tuple[bool, Geom2d_Curve, float]`
- A: `ConvertCurve2d(self, aCurve: Geom2d_Curve | None, C: Geom2d_Curve | None, IsConvert: bool, First: float, Last: float, TolCur: float, IsOf: bool = True) -> tuple[bool, Geom2d_Curve, float]`

#### ShapeCustom_BSplineRestriction.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### ShapeCustom_ConvertToBSpline.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### ShapeCustom_ConvertToRevolution.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### ShapeCustom_Curve2d.SimplifyBSpline2d (in/out: theBSpline2d)

- B: `SimplifyBSpline2d_s(theTolerance: float) -> tuple[bool, Geom2d_BSplineCurve]`
- A: `SimplifyBSpline2d_s(theBSpline2d: Geom2d_BSplineCurve | None, theTolerance: float) -> tuple[bool, Geom2d_BSplineCurve]`

#### ShapeCustom_DirectModification.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### ShapeCustom_SweptToElementary.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

#### ShapeCustom_TrsfModification.NewCurve2d (in/out: C, Tol)

- B: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face) -> tuple[bool, Geom2d_Curve, float]`
- A: `NewCurve2d(self, E: TopoDS_Edge, F: TopoDS_Face, NewE: TopoDS_Edge, NewF: TopoDS_Face, C: Geom2d_Curve | None, Tol: float) -> tuple[bool, Geom2d_Curve, float]`

### ShapeExtend

#### ShapeExtend_Explorer.DispatchList (in/out: compounds, compsols, edges, faces, shells, solids, vertices, wires)

- B: `DispatchList(self, list: NCollection_HSequence__TopoDS_Shape | None) -> tuple[NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape]`
- A: `DispatchList(self, list: NCollection_HSequence__TopoDS_Shape | None, vertices: NCollection_HSequence__TopoDS_Shape | None, edges: NCollection_HSequence__TopoDS_Shape | None, wires: NCollection_HSequence__TopoDS_Shape | None, faces: NCollection_HSequence__TopoDS_Shape | None, shells: NCollection_HSequence__TopoDS_Shape | None, solids: NCollection_HSequence__TopoDS_Shape | None, compsols: NCollection_HSequence__TopoDS_Shape | None, compounds: NCollection_HSequence__TopoDS_Shape | None) -> tuple[NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape, NCollection_HSequence__TopoDS_Shape]`

### ShapeFix

#### ShapeFix_IntersectionTool.FixSelfIntersectWire (in/out: NbCut, NbRemoved, NbSplit, sewd)

- B: `FixSelfIntersectWire(self, face: TopoDS_Face) -> tuple[bool, ShapeExtend_WireData, int, int, int]`
- A: `FixSelfIntersectWire(self, sewd: ShapeExtend_WireData | None, face: TopoDS_Face, NbSplit: int, NbCut: int, NbRemoved: int) -> tuple[bool, ShapeExtend_WireData, int, int, int]`

### ShapeUpgrade

#### ShapeUpgrade_FixSmallBezierCurves.Approx (in/out: Curve2d, Curve2dR, Curve3d, First, Last)

- B: `Approx(self) -> tuple[bool, Geom_Curve, Geom2d_Curve, Geom2d_Curve, float, float]`
- A: `Approx(self, Curve3d: Geom_Curve | None, Curve2d: Geom2d_Curve | None, Curve2dR: Geom2d_Curve | None, First: float, Last: float) -> tuple[bool, Geom_Curve, Geom2d_Curve, Geom2d_Curve, float, float]`

#### ShapeUpgrade_FixSmallCurves.Approx (in/out: Curve2d, Curve2dR, Curve3d, First, Last)

- B: `Approx(self) -> tuple[bool, Geom_Curve, Geom2d_Curve, Geom2d_Curve, float, float]`
- A: `Approx(self, Curve3d: Geom_Curve | None, Curve2d: Geom2d_Curve | None, Curve2dR: Geom2d_Curve | None, First: float, Last: float) -> tuple[bool, Geom_Curve, Geom2d_Curve, Geom2d_Curve, float, float]`

### Standard

#### Standard_Dump.InitValue (in/out: theStreamPos)

- B: `InitValue_s(theStreamStr: TCollection_AsciiString, theValue: TCollection_AsciiString) -> tuple[bool, int]`
- A: `InitValue_s(theStreamStr: TCollection_AsciiString, theStreamPos: int, theValue: TCollection_AsciiString) -> tuple[bool, int]`

#### Standard_Dump.ProcessFieldName (in/out: theStreamPos)

- B: `ProcessFieldName_s(theStreamStr: TCollection_AsciiString, theName: TCollection_AsciiString) -> tuple[bool, int]`
- A: `ProcessFieldName_s(theStreamStr: TCollection_AsciiString, theName: TCollection_AsciiString, theStreamPos: int) -> tuple[bool, int]`

#### Standard_Dump.ProcessStreamName (in/out: theStreamPos)

- B: `ProcessStreamName_s(theStreamStr: TCollection_AsciiString, theName: TCollection_AsciiString) -> tuple[bool, int]`
- A: `ProcessStreamName_s(theStreamStr: TCollection_AsciiString, theName: TCollection_AsciiString, theStreamPos: int) -> tuple[bool, int]`

### StepAP209

#### StepAP209_Construct.CreateAdding203Entities (in/out: aModel)

- B: `CreateAdding203Entities(self, PD: StepBasic_ProductDefinition | None) -> tuple[bool, StepData_StepModel]`
- A: `CreateAdding203Entities(self, PD: StepBasic_ProductDefinition | None, aModel: StepData_StepModel | None) -> tuple[bool, StepData_StepModel]`

### StepData

#### StepData_DefaultGeneral.CheckCase (in/out: ach)

- B: `CheckCase(self, casenum: int, ent: Standard_Transient | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `CheckCase(self, casenum: int, ent: Standard_Transient | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### StepData_FreeFormEntity.Reorder (in/out: ent)

- B: `Reorder_s() -> tuple[bool, StepData_FreeFormEntity]`
- A: `Reorder_s(ent: StepData_FreeFormEntity | None) -> tuple[bool, StepData_FreeFormEntity]`

#### StepData_GeneralModule.CheckCase (in/out: ach)

- B: `CheckCase(self, casenum: int, ent: Standard_Transient | None, shares: Interface_ShareTool) -> Interface_Check`
- A: `CheckCase(self, casenum: int, ent: Standard_Transient | None, shares: Interface_ShareTool, ach: Interface_Check | None) -> Interface_Check`

#### StepData_ReadWriteModule.Read (in/out: ach)

- B: `Read(self, CN: int, data: Interface_FileReaderData | None, num: int, ent: Standard_Transient | None) -> Interface_Check`
- A: `Read(self, CN: int, data: Interface_FileReaderData | None, num: int, ach: Interface_Check | None, ent: Standard_Transient | None) -> Interface_Check`

#### StepData_ReadWriteModule.ReadStep (in/out: ach)

- B: `ReadStep(self, CN: int, data: StepData_StepReaderData | None, num: int, ent: Standard_Transient | None) -> Interface_Check`
- A: `ReadStep(self, CN: int, data: StepData_StepReaderData | None, num: int, ach: Interface_Check | None, ent: Standard_Transient | None) -> Interface_Check`

#### StepData_StepModel.VerifyCheck (in/out: ach)

- B: `VerifyCheck(self) -> Interface_Check`
- A: `VerifyCheck(self, ach: Interface_Check | None) -> Interface_Check`

#### StepData_StepReaderData.CheckDerived (in/out: ach)

- B: `CheckDerived(self, num: int, nump: int, mess: str, errstat: bool = False) -> tuple[bool, Interface_Check]`
- A: `CheckDerived(self, num: int, nump: int, mess: str, ach: Interface_Check | None, errstat: bool = False) -> tuple[bool, Interface_Check]`

#### StepData_StepReaderData.CheckNbParams (in/out: ach)

- B: `CheckNbParams(self, num: int, nbreq: int, mess: str = '') -> tuple[bool, Interface_Check]`
- A: `CheckNbParams(self, num: int, nbreq: int, ach: Interface_Check | None, mess: str = '') -> tuple[bool, Interface_Check]`

#### StepData_StepReaderData.FailEnumValue (in/out: ach)

- B: `FailEnumValue(self, num: int, nump: int, mess: str) -> Interface_Check`
- A: `FailEnumValue(self, num: int, nump: int, mess: str, ach: Interface_Check | None) -> Interface_Check`

#### StepData_StepReaderData.NamedForComplex (in/out: ach, num)

- B: `NamedForComplex(self, name: str, num0: int) -> tuple[bool, int, Interface_Check]`
- A: `NamedForComplex(self, name: str, num0: int, num: int, ach: Interface_Check | None) -> tuple[bool, int, Interface_Check]`
- B: `NamedForComplex(self, theName: str, theShortName: str, num0: int) -> tuple[bool, int, Interface_Check]`
- A: `NamedForComplex(self, theName: str, theShortName: str, num0: int, num: int, ach: Interface_Check | None) -> tuple[bool, int, Interface_Check]`

#### StepData_StepReaderData.ReadAny (in/out: ach, val)

- B: `ReadAny(self, num: int, nump: int, mess: str, descr: StepData_PDescr | None) -> tuple[bool, Interface_Check, Standard_Transient]`
- A: `ReadAny(self, num: int, nump: int, mess: str, ach: Interface_Check | None, descr: StepData_PDescr | None, val: Standard_Transient | None) -> tuple[bool, Interface_Check, Standard_Transient]`

#### StepData_StepReaderData.ReadBoolean (in/out: ach)

- B: `ReadBoolean(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, bool]`
- A: `ReadBoolean(self, num: int, nump: int, mess: str, ach: Interface_Check | None) -> tuple[bool, Interface_Check, bool]`

#### StepData_StepReaderData.ReadEntity (in/out: ach, ent)

- B: `ReadEntity(self, num: int, nump: int, mess: str, atype: Standard_Type | None) -> tuple[bool, Interface_Check, Standard_Transient]`
- A: `ReadEntity(self, num: int, nump: int, mess: str, ach: Interface_Check | None, atype: Standard_Type | None, ent: Standard_Transient | None) -> tuple[bool, Interface_Check, Standard_Transient]`
- B: `ReadEntity(self, num: int, nump: int, mess: str, sel: StepData_SelectType) -> tuple[bool, Interface_Check]`
- A: `ReadEntity(self, num: int, nump: int, mess: str, ach: Interface_Check | None, sel: StepData_SelectType) -> tuple[bool, Interface_Check]`

#### StepData_StepReaderData.ReadEnum (in/out: ach, val)

- B: `ReadEnum(self, num: int, nump: int, mess: str, enumtool: StepData_EnumTool) -> tuple[bool, Interface_Check, int]`
- A: `ReadEnum(self, num: int, nump: int, mess: str, ach: Interface_Check | None, enumtool: StepData_EnumTool, val: int) -> tuple[bool, Interface_Check, int]`

#### StepData_StepReaderData.ReadInteger (in/out: ach, val)

- B: `ReadInteger(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, int]`
- A: `ReadInteger(self, num: int, nump: int, mess: str, ach: Interface_Check | None, val: int) -> tuple[bool, Interface_Check, int]`

#### StepData_StepReaderData.ReadList (in/out: ach)

- B: `ReadList(self, num: int, descr: StepData_ESDescr | None, list: StepData_FieldList) -> tuple[bool, Interface_Check]`
- A: `ReadList(self, num: int, ach: Interface_Check | None, descr: StepData_ESDescr | None, list: StepData_FieldList) -> tuple[bool, Interface_Check]`

#### StepData_StepReaderData.ReadLogical (in/out: ach, flag)

- B: `ReadLogical(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, StepData_Logical]`
- A: `ReadLogical(self, num: int, nump: int, mess: str, ach: Interface_Check | None, flag: StepData_Logical) -> tuple[bool, Interface_Check, StepData_Logical]`

#### StepData_StepReaderData.ReadMember (in/out: ach, val)

- B: `ReadMember(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, StepData_SelectMember]`
- A: `ReadMember(self, num: int, nump: int, mess: str, ach: Interface_Check | None, val: StepData_SelectMember | None) -> tuple[bool, Interface_Check, StepData_SelectMember]`

#### StepData_StepReaderData.ReadReal (in/out: ach, val)

- B: `ReadReal(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, float]`
- A: `ReadReal(self, num: int, nump: int, mess: str, ach: Interface_Check | None, val: float) -> tuple[bool, Interface_Check, float]`

#### StepData_StepReaderData.ReadString (in/out: ach, val)

- B: `ReadString(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, TCollection_HAsciiString]`
- A: `ReadString(self, num: int, nump: int, mess: str, ach: Interface_Check | None, val: TCollection_HAsciiString | None) -> tuple[bool, Interface_Check, TCollection_HAsciiString]`

#### StepData_StepReaderData.ReadSubList (in/out: ach)

- B: `ReadSubList(self, num: int, nump: int, mess: str, optional: bool = False, lenmin: int = \1, lenmax: int = \2) -> tuple[bool, Interface_Check, int]`
- A: `ReadSubList(self, num: int, nump: int, mess: str, ach: Interface_Check | None, optional: bool = False, lenmin: int = \1, lenmax: int = \2) -> tuple[bool, Interface_Check, int]`

#### StepData_StepReaderData.ReadTypedParam (in/out: ach, numr, numrp)

- B: `ReadTypedParam(self, num: int, nump: int, mustbetyped: bool, mess: str, typ: TCollection_AsciiString) -> tuple[bool, Interface_Check, int, int]`
- A: `ReadTypedParam(self, num: int, nump: int, mustbetyped: bool, mess: str, ach: Interface_Check | None, numr: int, numrp: int, typ: TCollection_AsciiString) -> tuple[bool, Interface_Check, int, int]`

#### StepData_StepReaderData.ReadXY (in/out: X, Y, ach)

- B: `ReadXY(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, float, float]`
- A: `ReadXY(self, num: int, nump: int, mess: str, ach: Interface_Check | None, X: float, Y: float) -> tuple[bool, Interface_Check, float, float]`

#### StepData_StepReaderData.ReadXYZ (in/out: X, Y, Z, ach)

- B: `ReadXYZ(self, num: int, nump: int, mess: str) -> tuple[bool, Interface_Check, float, float, float]`
- A: `ReadXYZ(self, num: int, nump: int, mess: str, ach: Interface_Check | None, X: float, Y: float, Z: float) -> tuple[bool, Interface_Check, float, float, float]`

#### StepData_StepReaderTool.AnalyseRecord (in/out: acheck)

- B: `AnalyseRecord(self, num: int, anent: Standard_Transient | None) -> tuple[bool, Interface_Check]`
- A: `AnalyseRecord(self, num: int, anent: Standard_Transient | None, acheck: Interface_Check | None) -> tuple[bool, Interface_Check]`

#### StepData_UndefinedEntity.ReadRecord (in/out: ach)

- B: `ReadRecord(self, SR: StepData_StepReaderData | None, num: int) -> Interface_Check`
- A: `ReadRecord(self, SR: StepData_StepReaderData | None, num: int, ach: Interface_Check | None) -> Interface_Check`

### StepSelect

#### StepSelect_WorkLibrary.ReadFile (in/out: model)

- B: `ReadFile(self, name: str, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`
- A: `ReadFile(self, name: str, model: Interface_InterfaceModel | None, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`

#### StepSelect_WorkLibrary.ReadStream (in/out: model)

- B: `ReadStream(self, theName: str, theIStream: typing.TextIO | typing.BinaryIO, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`
- A: `ReadStream(self, theName: str, theIStream: typing.TextIO | typing.BinaryIO, model: Interface_InterfaceModel | None, protocol: Interface_Protocol | None) -> tuple[int, Interface_InterfaceModel]`

### StepToTopoDS

#### StepToTopoDS_GeometricTool.UpdateParam3d (in/out: w1, w2)

- B: `UpdateParam3d_s(C: Geom_Curve | None, preci: float) -> tuple[bool, float, float]`
- A: `UpdateParam3d_s(C: Geom_Curve | None, w1: float, w2: float, preci: float) -> tuple[bool, float, float]`

### TDF

#### TDF_CopyLabel.ExternalReferences (in/out: aDataSet)

- B: `ExternalReferences_s(aRefLab: TDF_Label, Lab: TDF_Label, aExternals: NCollection_Map__Handle_TDF_Attribute, aFilter: TDF_IDFilter) -> TDF_DataSet`
- A: `ExternalReferences_s(aRefLab: TDF_Label, Lab: TDF_Label, aExternals: NCollection_Map__Handle_TDF_Attribute, aFilter: TDF_IDFilter, aDataSet: TDF_DataSet | None) -> TDF_DataSet`

### TDocStd

#### TDocStd_Application.Open (in/out: theDoc)

- B: `Open(self, theIStream: typing.BinaryIO, theFilter: PCDM_ReaderFilter | None, theRange: Message_ProgressRange = ...) -> tuple[PCDM_ReaderStatus, TDocStd_Document]`
- A: `Open(self, theIStream: typing.BinaryIO, theDoc: TDocStd_Document | None, theFilter: PCDM_ReaderFilter | None, theRange: Message_ProgressRange = ...) -> tuple[PCDM_ReaderStatus, TDocStd_Document]`
- B: `Open(self, theIStream: typing.BinaryIO, theRange: Message_ProgressRange = ...) -> tuple[PCDM_ReaderStatus, TDocStd_Document]`
- A: `Open(self, theIStream: typing.BinaryIO, theDoc: TDocStd_Document | None, theRange: Message_ProgressRange = ...) -> tuple[PCDM_ReaderStatus, TDocStd_Document]`

### TPrsStd

#### TPrsStd_AxisDriver.Update (in/out: anAISObject)

- B: `Update(self, aLabel: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, aLabel: TDF_Label, anAISObject: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

#### TPrsStd_ConstraintDriver.Update (in/out: anAISObject)

- B: `Update(self, aLabel: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, aLabel: TDF_Label, anAISObject: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

#### TPrsStd_ConstraintTools.ComputeAngle (in/out: anAIS)

- B: `ComputeAngle_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeAngle_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeAngleForOneFace (in/out: anAIS)

- B: `ComputeAngleForOneFace_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeAngleForOneFace_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeCoincident (in/out: anAIS)

- B: `ComputeCoincident_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeCoincident_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeConcentric (in/out: anAIS)

- B: `ComputeConcentric_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeConcentric_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeDiameter (in/out: anAIS)

- B: `ComputeDiameter_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeDiameter_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeDistance (in/out: anAIS)

- B: `ComputeDistance_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeDistance_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeEqualDistance (in/out: anAIS)

- B: `ComputeEqualDistance_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeEqualDistance_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeEqualRadius (in/out: anAIS)

- B: `ComputeEqualRadius_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeEqualRadius_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeFix (in/out: anAIS)

- B: `ComputeFix_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeFix_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeMaxRadius (in/out: anAIS)

- B: `ComputeMaxRadius_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeMaxRadius_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeMidPoint (in/out: anAIS)

- B: `ComputeMidPoint_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeMidPoint_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeMinRadius (in/out: anAIS)

- B: `ComputeMinRadius_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeMinRadius_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeOffset (in/out: anAIS)

- B: `ComputeOffset_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeOffset_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeParallel (in/out: anAIS)

- B: `ComputeParallel_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeParallel_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputePerpendicular (in/out: anAIS)

- B: `ComputePerpendicular_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputePerpendicular_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputePlacement (in/out: anAIS)

- B: `ComputePlacement_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputePlacement_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeRadius (in/out: anAIS)

- B: `ComputeRadius_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeRadius_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeRound (in/out: anAIS)

- B: `ComputeRound_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeRound_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeSymmetry (in/out: anAIS)

- B: `ComputeSymmetry_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeSymmetry_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_ConstraintTools.ComputeTangent (in/out: anAIS)

- B: `ComputeTangent_s__AIS_InteractiveObject(aConst: TDataXtd_Constraint | None) -> AIS_InteractiveObject`
- A: `ComputeTangent_s(aConst: TDataXtd_Constraint | None, anAIS: AIS_InteractiveObject | None) -> AIS_InteractiveObject`

#### TPrsStd_Driver.Update (in/out: ais)

- B: `Update(self, L: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, L: TDF_Label, ais: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

#### TPrsStd_GeometryDriver.Update (in/out: anAISObject)

- B: `Update(self, aLabel: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, aLabel: TDF_Label, anAISObject: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

#### TPrsStd_NamedShapeDriver.Update (in/out: anAISObject)

- B: `Update(self, aLabel: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, aLabel: TDF_Label, anAISObject: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

#### TPrsStd_PlaneDriver.Update (in/out: anAISObject)

- B: `Update(self, aLabel: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, aLabel: TDF_Label, anAISObject: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

#### TPrsStd_PointDriver.Update (in/out: anAISObject)

- B: `Update(self, aLabel: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, aLabel: TDF_Label, anAISObject: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

### TopOpeBRep

#### TopOpeBRep_FacesFiller.ProcessVPondgE (in/out: CPIfound, EPIfound, ICPI, IEPI, PVIndex, PVKind)

- B: `ProcessVPondgE(self, VP: TopOpeBRep_VPointInter, ShapeIndex: int) -> tuple[bool, TopOpeBRepDS_Kind, int, bool, TopOpeBRepDS_Interference, bool, TopOpeBRepDS_Interference]`
- A: `ProcessVPondgE(self, VP: TopOpeBRep_VPointInter, ShapeIndex: int, PVKind: TopOpeBRepDS_Kind, PVIndex: int, EPIfound: bool, IEPI: TopOpeBRepDS_Interference | None, CPIfound: bool, ICPI: TopOpeBRepDS_Interference | None) -> tuple[bool, TopOpeBRepDS_Kind, int, bool, TopOpeBRepDS_Interference, bool, TopOpeBRepDS_Interference]`

### TopOpeBRepDS

#### FUN_ds_FEIGb1TO0 (in/out: HDS)

- B: `FUN_ds_FEIGb1TO0(MEspON: NCollection_DataMap__TopoDS_Shape__TopOpeBRepDS_ListOfShapeOn1State__TopTools_ShapeMapHasher) -> TopOpeBRepDS_HDataStructure`
- A: `FUN_ds_FEIGb1TO0(HDS: TopOpeBRepDS_HDataStructure | None, MEspON: NCollection_DataMap__TopoDS_Shape__TopOpeBRepDS_ListOfShapeOn1State__TopTools_ShapeMapHasher) -> TopOpeBRepDS_HDataStructure`

### TopOpeBRepTool

#### TopOpeBRepTool_ShapeTool.AdjustOnPeriodic (in/out: u, v)

- B: `AdjustOnPeriodic_s(S: TopoDS_Shape) -> tuple[float, float]`
- A: `AdjustOnPeriodic_s(S: TopoDS_Shape, u: float, v: float) -> tuple[float, float]`

#### FUN_nearestISO (in/out: xinf, xsup)

- B: `FUN_nearestISO(F: TopoDS_Face, xpar: float, isoU: bool) -> tuple[bool, float, float]`
- A: `FUN_nearestISO(F: TopoDS_Face, xpar: float, isoU: bool, xinf: float, xsup: float) -> tuple[bool, float, float]`

#### FUN_tool_maxtol (in/out: tol)

- B: `FUN_tool_maxtol(S: TopoDS_Shape, typ: TopAbs_ShapeEnum) -> tuple[bool, float]`
- A: `FUN_tool_maxtol(S: TopoDS_Shape, typ: TopAbs_ShapeEnum, tol: float) -> tuple[bool, float]`

### TopoDSToStep

#### TopoDSToStep_WireframeBuilder.GetTrimmedCurveFromEdge (in/out: L)

- B: `GetTrimmedCurveFromEdge(self, E: TopoDS_Edge, F: TopoDS_Face, M: NCollection_DataMap__TopoDS_Shape__Handle_Standard_Transient__TopTools_ShapeMapHasher, theLocalFactors: StepData_Factors = ...) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`
- A: `GetTrimmedCurveFromEdge(self, E: TopoDS_Edge, F: TopoDS_Face, M: NCollection_DataMap__TopoDS_Shape__Handle_Standard_Transient__TopTools_ShapeMapHasher, L: NCollection_HSequence__Handle_Standard_Transient | None, theLocalFactors: StepData_Factors = ...) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`

#### TopoDSToStep_WireframeBuilder.GetTrimmedCurveFromFace (in/out: L)

- B: `GetTrimmedCurveFromFace(self, F: TopoDS_Face, M: NCollection_DataMap__TopoDS_Shape__Handle_Standard_Transient__TopTools_ShapeMapHasher, theLocalFactors: StepData_Factors = ...) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`
- A: `GetTrimmedCurveFromFace(self, F: TopoDS_Face, M: NCollection_DataMap__TopoDS_Shape__Handle_Standard_Transient__TopTools_ShapeMapHasher, L: NCollection_HSequence__Handle_Standard_Transient | None, theLocalFactors: StepData_Factors = ...) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`

#### TopoDSToStep_WireframeBuilder.GetTrimmedCurveFromShape (in/out: L)

- B: `GetTrimmedCurveFromShape(self, S: TopoDS_Shape, M: NCollection_DataMap__TopoDS_Shape__Handle_Standard_Transient__TopTools_ShapeMapHasher, theLocalFactors: StepData_Factors = ...) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`
- A: `GetTrimmedCurveFromShape(self, S: TopoDS_Shape, M: NCollection_DataMap__TopoDS_Shape__Handle_Standard_Transient__TopTools_ShapeMapHasher, L: NCollection_HSequence__Handle_Standard_Transient | None, theLocalFactors: StepData_Factors = ...) -> tuple[bool, NCollection_HSequence__Handle_Standard_Transient]`

### VrmlAPI

#### VrmlAPI_Writer.SetAmbientColorToMaterial (in/out: aMaterial)

- B: `SetAmbientColorToMaterial(self, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`
- A: `SetAmbientColorToMaterial(self, aMaterial: Vrml_Material | None, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`

#### VrmlAPI_Writer.SetDiffuseColorToMaterial (in/out: aMaterial)

- B: `SetDiffuseColorToMaterial(self, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`
- A: `SetDiffuseColorToMaterial(self, aMaterial: Vrml_Material | None, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`

#### VrmlAPI_Writer.SetEmissiveColorToMaterial (in/out: aMaterial)

- B: `SetEmissiveColorToMaterial(self, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`
- A: `SetEmissiveColorToMaterial(self, aMaterial: Vrml_Material | None, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`

#### VrmlAPI_Writer.SetShininessToMaterial (in/out: aMaterial)

- B: `SetShininessToMaterial(self, aShininess: float) -> Vrml_Material`
- A: `SetShininessToMaterial(self, aMaterial: Vrml_Material | None, aShininess: float) -> Vrml_Material`

#### VrmlAPI_Writer.SetSpecularColorToMaterial (in/out: aMaterial)

- B: `SetSpecularColorToMaterial(self, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`
- A: `SetSpecularColorToMaterial(self, aMaterial: Vrml_Material | None, Color: NCollection_HArray1__Quantity_Color | None) -> Vrml_Material`

#### VrmlAPI_Writer.SetTransparencyToMaterial (in/out: aMaterial)

- B: `SetTransparencyToMaterial(self, aTransparency: float) -> Vrml_Material`
- A: `SetTransparencyToMaterial(self, aMaterial: Vrml_Material | None, aTransparency: float) -> Vrml_Material`

### XCAFDoc

#### XCAFDoc_ShapeTool.FindSHUO (in/out: theSHUOAttr)

- B: `FindSHUO_s(Labels: NCollection_Sequence__TDF_Label) -> tuple[bool, XCAFDoc_GraphNode]`
- A: `FindSHUO_s(Labels: NCollection_Sequence__TDF_Label, theSHUOAttr: XCAFDoc_GraphNode | None) -> tuple[bool, XCAFDoc_GraphNode]`

### XCAFPrs

#### XCAFPrs_Driver.Update (in/out: ais)

- B: `Update(self, L: TDF_Label) -> tuple[bool, AIS_InteractiveObject]`
- A: `Update(self, L: TDF_Label, ais: AIS_InteractiveObject | None) -> tuple[bool, AIS_InteractiveObject]`

### XSAlgo

#### XSAlgo_AlgoContainer.ProcessShape (in/out: theInfo)

- B: `ProcessShape(self, theShape: TopoDS_Shape, thePrec: float, theMaxTol: float, thePrscfile: str, thePseq: str, theProgress: Message_ProgressRange = ..., theNonManifold: bool = \1, theDetailingLevel: TopAbs_ShapeEnum = \2) -> tuple[TopoDS_Shape, Standard_Transient]`
- A: `ProcessShape(self, theShape: TopoDS_Shape, thePrec: float, theMaxTol: float, thePrscfile: str, thePseq: str, theInfo: Standard_Transient | None, theProgress: Message_ProgressRange = ..., theNonManifold: bool = \1, theDetailingLevel: TopAbs_ShapeEnum = \2) -> tuple[TopoDS_Shape, Standard_Transient]`

### XSControl

#### XSControl_FuncShape.MoreShapes (in/out: list)

- B: `MoreShapes_s(session: XSControl_WorkSession | None, name: str) -> tuple[int, NCollection_HSequence__TopoDS_Shape]`
- A: `MoreShapes_s(session: XSControl_WorkSession | None, list: NCollection_HSequence__TopoDS_Shape | None, name: str) -> tuple[int, NCollection_HSequence__TopoDS_Shape]`

#### XSControl_Utils.DateValues (in/out: dd, hh, mm, mn, ss, yy)

- B: `DateValues(self, text: str) -> tuple[int, int, int, int, int, int]`
- A: `DateValues(self, text: str, yy: int, mm: int, dd: int, hh: int, mn: int, ss: int) -> tuple[int, int, int, int, int, int]`

### XmlMDF

#### XmlMDF.FromTo (in/out: aTarget)

- B: `FromTo_s(aSource: LDOM_Element, aReloc: XmlObjMgt_RRelocationTable, aDrivers: XmlMDF_ADriverTable | None, theRange: Message_ProgressRange = ...) -> tuple[bool, TDF_Data]`
- A: `FromTo_s(aSource: LDOM_Element, aTarget: TDF_Data | None, aReloc: XmlObjMgt_RRelocationTable, aDrivers: XmlMDF_ADriverTable | None, theRange: Message_ProgressRange = ...) -> tuple[bool, TDF_Data]`
