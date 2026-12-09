"""Hand-written NCollection binders (Binding-Rules.md 7a), all 16 kinds, instantiated by the generator."""
import gc
import re
import sys
from pathlib import Path

import pytest

from nanocct import NCollection, Standard, TColStd
from nanocct._templates import Generic

A = NCollection.NCollection_Array1__double                         # every instantiation lives in nanocct.NCollection (Binding-Rules.md 7a)
AH = NCollection.NCollection_Array1__Handle_Standard_Persistent
H = NCollection.NCollection_HArray1__Handle_Standard_Persistent


def test_array1_occt_api():
    a = A(1, 5)
    a.Init(0.5)
    a.SetValue(3, 7.0)
    assert (a.Lower(), a.Upper(), a.Length(), a.Size()) == (1, 5, 5, 5)
    assert a.Value(3) == 7.0
    assert a(3) == 7.0                                         # OCCT operator() alias of Value
    assert a[3] == 7.0                                         # OCCT operator[] alias of Value (OCCT index!)
    assert (a.First(), a.Last()) == (0.5, 0.5)
    assert a.At(2) == 7.0                                      # 0-based checked access
    assert A(3).Lower() == 0 and A(3).Upper() == 2             # zero-based constructor


def test_array1_python_additions():
    a = A(1, 3)
    a.Init(1.0)
    a[2] = 9.0                                                 # __setitem__ -> SetValue
    assert len(a) == 3                                         # __len__ -> Length
    assert list(a) == [1.0, 9.0, 1.0]                          # __iter__ Lower..Upper


def test_array1_out_of_range_is_occt_exception():
    with pytest.raises(Standard.Standard_OutOfRange):
        A(1, 3)[4]


def test_array1_copy_and_assign():
    a = A(1, 2)
    a.Init(1.0)
    b = A(a)
    b.SetValue(1, -1.0)
    assert a[1] == 1.0 and b[1] == -1.0
    assert A().Assign(b)[1] == -1.0


def test_array1_of_handles_null_is_none():
    a = AH(1, 2)
    assert a.Value(1) is None
    p = Standard.Standard_Persistent()
    a.SetValue(1, p)
    assert a.Value(1) is p                                     # same object through the handle caster
    assert p.GetRefCount() == 2                                # array + Python holder


def test_harray1_is_an_array1_with_transient_members():
    h = H(5, 9)                                                # Lower() = 5: catches an unadjusted Transient pointer
    assert h.GetRefCount() == 1
    assert h.DynamicType().Name() == "NCollection_HArray1"
    assert h.IsKind("Standard_Transient") is True
    assert h.Length() == 5 and len(h) == 5 and h.Value(5) is None
    assert isinstance(h, AH)                                   # nanobind base = the offset-0 base NCollection_Array1
    assert not isinstance(h, Standard.Standard_Transient)      # the Transient base is at a non-zero offset (Runtime.md 5.2)
    assert type(h.Array1()) is AH                              # sliced copy of the array part
    assert h.ChangeArray1() is h                               # mutable view = the object itself


def test_harray1_passes_as_array1_and_as_transient_handle():
    h = H(1, 2)
    b = AH()
    b.Assign(h)                                                # C++: const NCollection_Array1<T>& (inherited base)
    assert b.Length() == 2
    seq = NCollection.NCollection_Sequence[Standard.Standard_Transient]()
    seq.Append(h)                                              # handle<Standard_Transient> parameter: MI registry up-cast
    assert h.GetRefCount() == 2
    back = seq.Value(1)                                        # handle<Standard_Transient> holding an HArray1: down-cast
    assert back is h and back.Lower() == 1
    with pytest.raises(TypeError):
        AH(1, 1).SetValue(1, h)                                # not a Standard_Persistent: rejected, no corruption


def test_the_pre_8_0_typedef_names_are_not_exposed():
    """nanocct is an OCCT 8 binding: the pre-8.0 aliases of src/Deprecated/NCollectionAliases
    (TColStd_Array1OfReal & co) are not bound -- the 8.0 spelling is the container itself
    (decision 2026-09-24, Binding-Rules.md 7a). 7c aliases that OCCT still declares as real classes stay."""
    assert not hasattr(TColStd, "TColStd_Array1OfReal")
    a = A(1, 3)
    a.Init(2.5)
    assert list(a) == [2.5, 2.5, 2.5]
    assert TColStd.TColStd_PackedMapOfInteger is not None      # 7c: bound as a class, not an alias


def test_docstrings_come_from_the_template_header():
    assert "Constant value access" in A.Value.__doc__
    assert "unidimensional arrays" in A.__doc__
    assert "Python addition" in A.__len__.__doc__


# R-DEPRECATED (Binding-Rules.md) in the hand-written binders: NCollection_Map is the only one of the 18 templates whose
# header carries Standard_DEPRECATED, on all 11 set operations. The note came only from the generated path until
# 2026-09-25, so these two assertions are what keeps ncollection.py reading the availability attribute.
DEPRECATED_MAP_MEMBERS = ("Union", "Unite", "HasIntersection", "Intersection", "Intersect",
                          "Subtraction", "Subtract", "Difference", "Differ", "IsEqual", "Contains")


@pytest.mark.parametrize("name", DEPRECATED_MAP_MEMBERS)
def test_deprecated_map_member_says_so_in_its_docstring(name):
    doc = getattr(NCollection.NCollection_Map__int, name).__doc__
    assert "Deprecated in OCCT: This method will be removed right after 7.9. release." in doc


def test_the_undeprecated_contains_overload_keeps_its_own_docstring():
    # Contains(theKey) is not deprecated and Contains(theOther) is; they share a Python name, so the binder gives the
    # deprecated one its own docstring constant and nanobind renders the two overloads separately
    blocks = NCollection.NCollection_Map__int.Contains.__doc__.split("``Contains(self, ")
    assert len(blocks) == 3                                                    # the signature header plus one per overload
    assert "Deprecated in OCCT" not in blocks[1]                               # theKey: int
    assert "Deprecated in OCCT" in blocks[2]                                   # theOther: NCollection_Map__int


def test_template_accessor_spelling():
    assert NCollection.NCollection_Array1[float] is A                                  # double -> float
    assert NCollection.NCollection_Array1[Standard.Standard_Persistent] is AH          # handle<X> -> X
    assert NCollection.NCollection_HArray1[Standard.Standard_Persistent] is H
    a = NCollection.NCollection_Array1[float](1, 2)
    a.Init(3.0)
    assert list(a) == [3.0, 3.0]
    with pytest.raises(TypeError, match="not bound"):
        NCollection.NCollection_Array1[bytes]                             # no OCCT signature uses Array1<bytes>
    with pytest.raises(TypeError, match="template"):
        NCollection.NCollection_Array1(1, 2)
    assert "NCollection_Array1__double" in NCollection.NCollection_Array1.bound()


# ---------------------------------------------------------------------------------------------- List
L = NCollection.NCollection_List[int]


def test_list_occt_api_and_python_additions():
    l = L()
    l.Append(1)
    l.Append(2)
    l.Prepend(0)
    assert (l.Extent(), l.Length(), l.Size(), len(l)) == (3, 3, 3, 3)
    assert (l.First(), l.Last()) == (0, 2)
    assert list(l) == [0, 1, 2]
    assert l.Contains(2) is True and (5 in l) is False           # Contains bound because int has operator==
    assert l.Remove(1) is True and list(l) == [0, 2]
    l.Reverse()
    assert list(l) == [2, 0]
    l.RemoveFirst()
    assert list(l) == [0]


def test_list_iterator_is_nested_class():
    l = L()
    for v in (0, 1, 2):
        l.Append(v)
    it = L.Iterator(l)                                           # NCollection_List<T>::Iterator
    seen = []
    while it.More():
        seen.append(it.Value())
        it.Next()
    assert seen == [0, 1, 2]
    it = L.Iterator(l)
    it.Next()
    l.InsertBefore(99, it)
    assert list(l) == [0, 99, 1, 2]
    assert L.Iterator.__qualname__ == "NCollection_List__int.Iterator"


def test_binder_iterators_are_python_iterators():
    """R-ITER applies to the hand-written binder Iterator classes too (2026-09-22): iterating yields Value() -- the
    element for List/Sequence, the key for Map, the value for DataMap -- and advances the Iterator itself, so it is
    exhausted afterwards, like a file (nb::make_iterator since 2026-09-27, not a __next__ on the object)."""
    l = L()
    for v in (3, 4):
        l.Append(v)
    it = L.Iterator(l)
    assert list(it) == [3, 4] and list(it) == [] and it.More() is False         # exhausted, like a file
    m = NCollection.NCollection_DataMap[int, float]()
    m.Bind(1, 1.5)
    m.Bind(2, 2.5)
    assert sorted(NCollection.NCollection_DataMap[int, float].Iterator(m)) == [1.5, 2.5]
    im = NCollection.NCollection_IndexedMap[float]()
    im.Add(7.0)
    im.Add(8.0)
    assert list(NCollection.NCollection_IndexedMap[float].Iterator(im)) == [7.0, 8.0]


# ------------------------------------------------------------------------------------------ Sequence
from nanocct import TCollection  # noqa: E402

S = NCollection.NCollection_Sequence[TCollection.TCollection_AsciiString]
HS = NCollection.NCollection_HSequence[TCollection.TCollection_AsciiString]


def _strs(seq):
    return [x.ToCString() for x in seq]


def test_sequence_occt_api():
    s = S()
    s.Append(TCollection.TCollection_AsciiString("a"))
    s.Append("b")                                                # implicit str -> TCollection_AsciiString
    s.Prepend("z")
    assert (s.Lower(), s.Upper(), s.Length(), len(s)) == (1, 3, 3, 3)
    assert s.Value(2).ToCString() == "a" and s(2).ToCString() == "a"
    assert s[3].ToCString() == "b"                               # Python addition (1-based, like Value)
    s.ChangeValue(1).AssignCat("!")                              # mutable view for class element types
    assert s.Value(1).ToCString() == "z!"
    s[2] = "B"
    s.Remove(3)
    assert _strs(s) == ["z!", "B"]
    with pytest.raises(Standard.Standard_OutOfRange):
        s.Value(9)


def test_hsequence_is_a_sequence_with_transient_members():
    s = S()
    s.Append("a")
    h = HS()
    h.Append("x")
    h.Append(s)                                                  # Append(SequenceType&)
    assert isinstance(h, S) and h.GetRefCount() == 1
    assert _strs(h) == ["x", "a"]
    assert type(h.Sequence()) is S and h.ChangeSequence() is h
    assert S(h).Length() == 2                                    # HSequence -> Sequence (copy constructor)


def test_sequence_and_list_have_no_pre_8_0_aliases():
    from nanocct import TColStd
    for gone in ("TColStd_SequenceOfAsciiString", "TColStd_ListOfInteger", "TColStd_HSequenceOfAsciiString"):
        assert not hasattr(TColStd, gone)


def test_occt_method_returning_a_container():
    from nanocct import Message
    printers = Message.Message.DefaultMessenger_s().Printers()
    assert type(printers).__name__ == "NCollection_Sequence__Handle_Message_Printer"
    assert len(printers) >= 1


# ------------------------------------------------------------------------------------ hashed kinds
Str = TCollection.TCollection_AsciiString


def test_map_set_operations():
    M = NCollection.NCollection_Map[int]
    m = M()
    assert m.Add(1) is True and m.Add(2) is True and m.Add(1) is False
    assert (m.Extent(), len(m)) == (2, 2)
    assert m.Contains(2) is True and (3 in m) is False
    assert sorted(m) == [1, 2]
    other = M()
    other.Add(2)
    other.Add(3)
    u = M()
    u.Union(m, other)
    assert sorted(u) == [1, 2, 3]
    assert m.HasIntersection(other) is True
    assert m.Remove(1) is True and sorted(m) == [2]
    it = M.Iterator(u)
    keys = []
    while it.More():
        keys.append(it.Key())
        it.Next()
    assert sorted(keys) == [1, 2, 3]


def test_datamap_scalar_values():
    D = NCollection.NCollection_DataMap[int, float]
    d = D()
    assert d.Bind(1, 1.5) is True
    d[2] = 2.5
    assert d.Find(1) == 1.5 and d(2) == 2.5 and d[2] == 2.5
    assert d.IsBound(3) is False and (2 in d) is True
    assert d.Seek(3) is None and d.Seek(1) == 1.5                # nullptr -> None, scalar -> value
    assert sorted(d.items()) == [(1, 1.5), (2, 2.5)]
    assert d.TryBound(1, 9.0) == 1.5                             # existing value wins
    assert d.Bound(3, 3.5) == 3.5 and d.UnBind(3) is True
    with pytest.raises(KeyError):                                 # the Python addition, as for a dict
        d[7]
    with pytest.raises(KeyError):
        del d[7]
    with pytest.raises(Standard.Standard_NoSuchObject):          # OCCT's operator() and Find keep OCCT's exception
        d(7)
    with pytest.raises(Standard.Standard_NoSuchObject):
        d.Find(7)


def test_datamap_class_values_are_views():
    D = NCollection.NCollection_DataMap[Str, Str]
    d = D()
    d.Bind("k", "v")                                             # str -> TCollection_AsciiString implicitly
    d.ChangeFind("k").AssignCat("!")
    assert d.Find("k").ToCString() == "v!"
    assert d.Seek("missing") is None
    assert type(d.Seek("k")) is Str


def test_indexed_map():
    IM = NCollection.NCollection_IndexedMap[Str]
    im = IM()
    assert (im.Add("a"), im.Add("b"), im.Add("a")) == (1, 2, 1)
    assert im.FindKey(2).ToCString() == "b" and im(2).ToCString() == "b" and im[2].ToCString() == "b"
    assert im.FindIndex("b") == 2
    assert [k.ToCString() for k in im] == ["a", "b"]
    it = IM.Iterator(im)
    assert (it.Index(), it.Value().ToCString()) == (1, "a")


def test_contained_returns_copies_or_none():
    """Contained (R-REFWRAP): the binders bind OCCT's const overload, as for every twin (R-CONST-TWIN): a copy of the key,
    or a (key, value) tuple of copies; None if the key is not in the map. NCollection_IndexedDataMap::Contained does not
    compile in OCCT 8.0.2 (aNode->Key() on a node that only has Key1()) and is not bound (docs/Excluded.md)."""
    m = NCollection.NCollection_Map[int]()
    m.Add(10)
    m.Add(20)
    assert (m.Contained(10), m.Contained(20), m.Contained(99)) == (10, 20, None)
    assert NCollection.NCollection_Map[int]().Contained(10) is None
    im = NCollection.NCollection_IndexedMap[Str]()
    im.Add("a")
    key = im.Contained("a")
    assert key.ToCString() == "a" and im.Contained("b") is None
    key.AssignCat("!")                                           # a copy: the map's key is unchanged
    assert im.FindKey(1).ToCString() == "a"
    d = NCollection.NCollection_DataMap[Str, Str]()
    d.Bind("k", "v")
    key, value = d.Contained("k")
    assert (key.ToCString(), value.ToCString()) == ("k", "v") and d.Contained("x") is None
    value.AssignCat("!")                                         # a copy: the value itself comes from ChangeFind
    assert d.Find("k").ToCString() == "v"
    assert not hasattr(NCollection.NCollection_IndexedDataMap[Str, Str], "Contained")


# The OCCT headers the build compiles against (deps/occt, deps/occt-manylinux or deps/occt-wasm, Build.md); not part of the wheel
def _occt_headers() -> Path:
    root = Path(__file__).parents[1]
    for prefix in (root / "deps" / "occt", root / "deps" / "occt-manylinux", root / "deps" / "occt-wasm"):
        for sub in ("include/opencascade", "inc"):
            d = prefix / sub
            if (d / "NCollection_IndexedDataMap.hxx").is_file():
                return d
    return root / "deps" / "occt" / "include" / "opencascade"


OCCT_HEADERS = _occt_headers()


def _indexeddatamap_contained_is_broken(header: str) -> bool:
    """True while NCollection_IndexedDataMap::Contained cannot compile: its const overload calls aNode->Key(), and the
    node class IndexedDataMapNode defines no Key() (it has Key1())."""
    contained = header[header.index("Contained(const TheKeyType& theKey1) const"):]
    contained = contained[:contained.index("\n  }\n")]
    node = header[header.index("class IndexedDataMapNode"):]
    node = node[:node.index("\n  };\n")]
    return "aNode->Key()" in contained and re.search(r"\bKey\(\)\s*(const\s*)?(noexcept\s*)?\{", node) is None


def test_canary_indexeddatamap_contained_still_does_not_compile():
    """The canary for NCollection_IndexedDataMap::Contained, left out because it does not compile in OCCT 8.0.2
    (docs/Excluded.md). When this fails, OCCT has fixed it: bind Contained in bind_NCollection_IndexedDataMap
    (contained_item, as the DataMap binder does), move it from "skipped" to "members" in generator/binders.py, and
    remove the Excluded.md row and the notes in Binding-Rules.md (7a, R-REFWRAP) and in
    test_contained_returns_copies_or_none."""
    header = OCCT_HEADERS / "NCollection_IndexedDataMap.hxx"
    if not header.is_file():
        pytest.skip("the OCCT headers of the build are not here (deps/occt)")
    assert _indexeddatamap_contained_is_broken(header.read_text(encoding="utf-8")), (
        "OCCT's NCollection_IndexedDataMap::Contained looks fixed: bind it (see this test's docstring)")


def test_localarray_toarray1_is_a_guarded_view():
    """NCollection_LocalArray::ToArray1() returns an NCollection_Array1 over the local array's own buffer. Reallocate and
    Allocate move that buffer when they grow it, so while the array lives a growing call is refused (R-VIEW-GUARD), as
    NCollection_LinearVector refuses Reserve; shrinking keeps the buffer of a double array. Before, the array read freed
    memory after Reallocate (2026-11-24)."""
    L = NCollection.NCollection_LocalArray[float]
    assert L is NCollection.NCollection_LocalArray__double
    local = L(2000)                                              # past MAX_ARRAY_SIZE (1024): on the heap
    view = local.ToArray1()
    view.Init(7.0)
    assert (local.Size(), view.Length(), view.Value(view.Lower())) == (2000, 2000, 7.0)   # one buffer
    with pytest.raises(BufferError):
        local.Reallocate(400000)
    with pytest.raises(BufferError):
        local.Allocate(400000)
    local.Reallocate(1000)                                       # shrinking keeps the buffer
    assert local.Size() == 1000 and view.Value(view.Lower()) == 7.0
    local = None
    gc.collect()
    assert view.Value(view.Lower()) == 7.0                       # the array keeps its local array alive
    small = L(10)                                                # inside the object
    view = small.ToArray1()
    with pytest.raises(BufferError):
        small.Reallocate(5000)                                   # into the heap: the inline buffer would be left behind
    view = None
    small.Reallocate(5000)
    assert small.Size() == 5000


def test_indexed_data_map():
    IDM = NCollection.NCollection_IndexedDataMap[Str, Str]
    idm = IDM()
    idm.Add("x", "1")
    idm.Add("y", "2")
    assert idm.FindFromKey("y").ToCString() == "2"
    assert idm.FindFromIndex(1).ToCString() == "1" and idm(2).ToCString() == "2" and idm[1].ToCString() == "1"
    assert idm.FindIndex("y") == 2
    assert [(k.ToCString(), v.ToCString()) for k, v in idm.items()] == [("x", "1"), ("y", "2")]
    idm.ChangeFromKey("x").AssignCat("!")
    assert idm.FindFromKey("x").ToCString() == "1!"
    assert idm.Seek("q") is None


def test_map_accessors_and_extra_instantiations():
    assert NCollection.NCollection_Map[int].__name__ == "NCollection_Map__int"
    assert NCollection.NCollection_DataMap[int, float].__name__ == "NCollection_DataMap__int__double"
    assert "NCollection_IndexedMap__TCollection_AsciiString" in NCollection.NCollection_IndexedMap.bound()


# ---------------------------------------------------------------------------- Array2, DynamicArray, DoubleMap, Shared
def test_array2():
    A2 = NCollection.NCollection_Array2[float]
    a = A2(1, 2, 1, 3)
    a.Init(0.0)
    a.SetValue(2, 3, 5.0)
    a[(1, 1)] = 1.0
    assert (a.NbRows(), a.NbColumns(), a.Length(), len(a)) == (2, 3, 6, 6)
    assert a.Value(2, 3) == 5.0 and a(2, 3) == 5.0 and a[(2, 3)] == 5.0
    assert list(a) == [1.0, 0.0, 0.0, 0.0, 0.0, 5.0]             # row-major, inherited from Array1
    assert isinstance(a, NCollection.NCollection_Array1[float])
    assert (a.LowerRow(), a.UpperRow(), a.LowerCol(), a.UpperCol()) == (1, 2, 1, 3)
    h = NCollection.NCollection_HArray2[float](3, 4, 1, 2, 7.0)
    assert h.GetRefCount() == 1 and h.NbRows() == 2 and list(h) == [7.0] * 4
    assert isinstance(h, A2) and type(h.Array2()) is A2 and A2(h).Length() == 4


def test_dynamic_array():
    V = NCollection.NCollection_DynamicArray[int]
    v = V()
    v.Append(10)
    v.Append(20)
    v.Append(30)
    assert list(v) == [10, 20, 30] and (v.Lower(), v.Upper(), len(v)) == (0, 2, 3)
    assert v[1] == 20 and v(1) == 20 and v.Value(1) == 20
    assert v.SetValue(0, 5) == 5
    v.EraseLast()
    assert list(v) == [5, 20]


def test_seek_is_a_copy_and_change_seek_a_view():
    """The const Seek/Seek1/Seek2 are copies, as Find is; only ChangeSeek hands out a view. nanobind has no const, so a
    const pointer bound as a view was writable: `dm.Seek1(1).AssignCat("!")` changed a DoubleMap *key*, which was then
    unfindable by either spelling (final review, 2026-09-30)."""
    m = NCollection.NCollection_DataMap[int, TCollection.TCollection_AsciiString]()
    m.Bind(1, "a")
    m.Seek(1).AssignCat("b")
    assert m.Find(1).ToCString() == "a"                               # the copy did not reach the map
    m.ChangeSeek(1).AssignCat("c")
    assert m.Find(1).ToCString() == "ac"                              # the view did
    assert m.Seek(2) is None and m.ChangeSeek(2) is None
    dm = NCollection.NCollection_DoubleMap[int, TCollection.TCollection_AsciiString]()
    dm.Bind(1, "one")
    dm.Seek1(1).AssignCat("!")
    assert dm.Find1(1).ToCString() == "one" and dm.IsBound2("one") is True and dm.Seek2("one") == 1


def test_double_map():
    DM = NCollection.NCollection_DoubleMap[int, TCollection.TCollection_AsciiString]
    dm = DM()
    dm.Bind(1, "one")
    dm.Bind(2, "two")
    assert dm.Find1(1).ToCString() == "one" and dm.Find2("two") == 2
    assert dm.IsBound1(3) is False and dm.IsBound2("two") is True
    assert dm.Seek1(9) is None and dm.Seek2("one") == 1
    assert [(k, s.ToCString()) for k, s in dm.items()] == [(1, "one"), (2, "two")]
    assert [(k, s.ToCString()) for k, s in dm] == [(1, "one"), (2, "two")]


def test_shared_is_the_wrapped_type_plus_transient():
    SM = NCollection.NCollection_Shared[NCollection.NCollection_Map[int]]
    sm = SM()
    sm.Add(3)
    sm.Add(4)
    assert isinstance(sm, NCollection.NCollection_Map[int]) and sorted(sm) == [3, 4] and len(sm) == 2
    assert sm.GetRefCount() == 1 and sm.IsKind("Standard_Transient") is True
    seq = NCollection.NCollection_Sequence[Standard.Standard_Transient]()
    seq.Append(sm)                                                # T is not the offset-0 base here: registry paths
    assert seq.Value(1) is sm and sm.GetRefCount() == 2


def test_linear_vector():
    from nanocct import BVH, MathRoot, NCollection
    v = NCollection.NCollection_LinearVector[float]()                          # OCCT 8 contiguous vector, 0-based, size_t indices
    v.Append(1.5)
    v.Append(2.5)
    v[0] = 0.5
    assert (len(v), v[1], list(v), v.First(), v.Last()) == (2, 2.5, [0.5, 2.5], 0.5, 2.5)
    assert v.ToArray1().Length() == 2 and v.Capacity() >= 2
    v.Erase(0)
    v.Resize(3, 9.0)
    assert list(v) == [2.5, 9.0, 9.0]
    v.Clear()
    assert v.IsEmpty()
    assert BVH.BVH_Array3d is NCollection.NCollection_LinearVector[BVH.BVH_Vec3d]   # typedef alias of a binder instantiation
    a = BVH.BVH_Array3d()
    a.Append(BVH.BVH_Vec3d(1.0, 2.0, 3.0))
    a.ChangeValue(0).SetValues(4.0, 5.0, 6.0)                                 # reference_internal for class elements
    assert a.Value(0).x() == 4.0
    assert type(MathRoot.MultipleResult().Roots) is NCollection.NCollection_DynamicArray[float]   # container-typed field


def test_linear_vector_to_array1_keeps_the_vector_alive():
    """ToArray1() is an Array1 over the vector's own buffer; it read freed (reused) memory once the vector was
    collected (2026-09-30)."""
    v = NCollection.NCollection_LinearVector[float]()
    for x in (24.0, 25.0, 26.0):
        v.Append(x)
    a = v.ToArray1()
    del v
    gc.collect()
    others = [NCollection.NCollection_LinearVector[float]() for _ in range(50)]
    for o in others:
        for _ in range(3):
            o.Append(7.0)
    assert [a.Value(i) for i in range(a.Lower(), a.Upper() + 1)] == [24.0, 25.0, 26.0]


def _generics() -> dict[str, type]:
    return {g.__name__: g for g in Generic.__subclasses__()}


def test_every_table_entry_is_a_bound_class_keyed_by_its_element_types():
    """The tables map the element types themselves -- as Python passes them to __class_getitem__: the type for one
    argument, a tuple for several -- to the bound class. A key the generator spelled wrong fails at import, so what
    is left to check is the shape: every key is a type (or a tuple of types), every value is the instantiation
    named after the rule, reachable under its concrete name, and the subscription returns exactly it."""
    generics = _generics()
    assert len(generics) == 18, sorted(generics)
    total = 0
    for name, G in generics.items():
        for key, cls in G._instances.items():
            total += 1
            types = key if isinstance(key, tuple) else (key,)
            assert all(isinstance(t, type) for t in types), (name, key)
            assert cls.__name__.startswith(name + "__"), (name, cls)
            assert getattr(NCollection, cls.__name__) is cls
            assert G[key] is cls
    assert total > 700, f"only {total} instantiations in the tables; did they stop being generated?"


def test_every_instantiation_is_an_instance_of_its_generic():
    """isinstance(x, NCollection_Array1) holds for every instantiation of every template (S1 + ABC, 2026-09-27):
    one rule, decided on the MRO, no exceptions for the kinds whose one nanobind base is already taken by C++."""
    for name, G in _generics().items():
        for cls in G._instances.values():
            assert issubclass(cls, G), (name, cls.__name__)


def test_generic_relations_are_exactly_the_cpp_bases():
    """An instantiation is also an instance of another generic exactly when C++ derives it from one: Array2<T> and
    HArray1<T> from Array1<T>, HArray2<T> from Array2<T>, HSequence<T> from Sequence<T>, and NCollection_Shared<T>
    from T. Anything else would be a false positive of the MRO rule."""
    generics = _generics()
    cpp_bases = {"NCollection_Array2": {"NCollection_Array1"}, "NCollection_HArray1": {"NCollection_Array1"},
                 "NCollection_HArray2": {"NCollection_Array2", "NCollection_Array1"},
                 "NCollection_HSequence": {"NCollection_Sequence"}}
    for name, G in generics.items():
        for cls in G._instances.values():
            also = {o for o, O in generics.items() if O is not G and issubclass(cls, O)}
            if name == "NCollection_Shared":                    # Shared<T> : Standard_Transient, T
                t = cls.__mro__[1] if cls.__mro__[1] is not object else None
                assert also == {o for o, O in generics.items() if O is not G and t is not None and issubclass(t, O)}, cls
            else:
                assert also == cpp_bases.get(name, set()), (cls.__name__, also)


def test_isinstance_against_the_generic_classes():
    from nanocct.gp import gp_Pnt
    a = NCollection.NCollection_Array1[gp_Pnt](1, 3)
    h = NCollection.NCollection_HArray1[float](1, 3)
    a2 = NCollection.NCollection_Array2[float](1, 2, 1, 2)
    h2 = NCollection.NCollection_HArray2[float](1, 2, 1, 2)
    hs = NCollection.NCollection_HSequence[float]()
    lst = NCollection.NCollection_List[gp_Pnt]()
    assert isinstance(a, NCollection.NCollection_Array1) and not isinstance(a, NCollection.NCollection_HArray1)
    assert isinstance(h, NCollection.NCollection_HArray1) and isinstance(h, NCollection.NCollection_Array1)
    assert not isinstance(h, NCollection.NCollection_Array2)
    assert isinstance(a2, NCollection.NCollection_Array2) and isinstance(a2, NCollection.NCollection_Array1)
    assert not isinstance(a2, NCollection.NCollection_HArray2)
    assert all(isinstance(h2, G) for G in (NCollection.NCollection_HArray2, NCollection.NCollection_Array2, NCollection.NCollection_Array1))
    assert isinstance(hs, NCollection.NCollection_HSequence) and isinstance(hs, NCollection.NCollection_Sequence)
    assert isinstance(lst, NCollection.NCollection_List) and not isinstance(lst, NCollection.NCollection_Array1)
    assert not isinstance(1.0, NCollection.NCollection_Array1)
    assert isinstance(a, NCollection.NCollection_Array1[gp_Pnt])           # the subscription *is* the class


def test_generic_subscription_errors():
    from nanocct.gp import gp_Pnt
    from nanocct.TopoDS import TopoDS_Shape
    from nanocct.TopTools import TopTools_ShapeMapHasher
    with pytest.raises(TypeError, match=r"NCollection_Array1\[gp_Pnt, gp_Pnt\] is not bound"):
        NCollection.NCollection_Array1[gp_Pnt, gp_Pnt]
    with pytest.raises(TypeError, match=r"NCollection_DataMap\[int\] is not bound"):
        NCollection.NCollection_DataMap[int]
    with pytest.raises(TypeError, match="unhashable"):
        NCollection.NCollection_Array1[[gp_Pnt]]
    with pytest.raises(TypeError, match="class template"):
        NCollection.NCollection_Map()
    three = NCollection.NCollection_IndexedDataMap[TopoDS_Shape, NCollection.NCollection_List[TopoDS_Shape], TopTools_ShapeMapHasher]
    assert three is NCollection.NCollection_IndexedDataMap__TopoDS_Shape__NCollection_List__TopoDS_Shape__TopTools_ShapeMapHasher


# ---------------------------------------------------------------------------------------------------------
# The C++ scalars without a Python type of their own: five marker keys. Four C++ scalars
# are spelled by their Python type (double -> float, int, bool, std::string -> str); float (32-bit), unsigned char,
# unsigned int, unsigned long and unsigned long long were reachable only by the concrete name until then.

def test_every_container_instantiation_is_reachable_by_the_generic_spelling():
    """The invariant the markers establish: no bound container instantiation that NCollection_X[...] cannot name.
    13 of 812 were unreachable before (all over the five scalars)."""
    generics = {n: g for n, g in vars(NCollection).items() if isinstance(g, type) and "_instances" in vars(g)}
    reachable = {c.__name__ for g in generics.values() for c in g._instances.values()}
    concrete = [n for n in dir(NCollection) if "__" in n and not n.startswith("_") and n.split("__")[0] in generics]
    assert len(concrete) > 800
    assert [n for n in concrete if n not in reachable] == []


# size_t and uint64_t are the C library's typedefs: `unsigned long` on glibc, `unsigned long long` on Windows, and on
# macOS size_t is `unsigned long` but uint64_t `unsigned long long` (the generated names on the three platforms, 2026-09-30)
_SIZE_T = "ulonglong" if sys.platform == "win32" else "ulong"
_UINT64 = "ulong" if sys.platform.startswith("linux") else "ulonglong"
_CXX = {"ulong": "unsigned_long", "ulonglong": "unsigned_long_long"}


@pytest.mark.parametrize("spelling, concrete", [
    ("NCollection_Array1[float32]", "NCollection_Array1__float"),
    ("NCollection_HArray1[float32]", "NCollection_HArray1__float"),
    ("NCollection_HArray1[uchar]", "NCollection_HArray1__unsigned_char"),
    ("NCollection_List[uchar]", "NCollection_List__unsigned_char"),
    ("NCollection_DynamicArray[uint]", "NCollection_DynamicArray__unsigned_int"),
    (f"NCollection_LinearVector[{_UINT64}]", f"NCollection_LinearVector__{_CXX[_UINT64]}"),           # uint64_t (BRepGraph)
    ("NCollection_DataMap[TCollection.TCollection_ExtendedString, uchar]", "NCollection_DataMap__TCollection_ExtendedString__unsigned_char"),
    ("NCollection_DataMap[uint, AIS.AIS_MouseGesture]", "NCollection_DataMap__unsigned_int__AIS_MouseGesture"),
    (f"NCollection_IndexedDataMap[{_SIZE_T}, Aspect.Aspect_Touch]", f"NCollection_IndexedDataMap__{_CXX[_SIZE_T]}__Aspect_Touch"),   # size_t
])
def test_a_marker_names_the_cxx_scalar(spelling, concrete):
    from nanocct import AIS, Aspect, TCollection
    from nanocct.NCollection import float32, uchar, uint, ulong, ulonglong  # noqa: F401 (used by eval)
    ns = {**vars(NCollection), "AIS": AIS, "Aspect": Aspect, "TCollection": TCollection}
    assert eval(spelling, ns) is getattr(NCollection, concrete)


def test_the_markers_are_python_types_and_the_plain_spelling_keeps_its_meaning():
    """Keys only: each subclasses the Python type of its values. [float] stays C++ double, [int] C++ int."""
    from nanocct.NCollection import float32, uchar, uint, ulong, ulonglong
    assert issubclass(float32, float) and all(issubclass(m, int) for m in (uchar, uint, ulong, ulonglong))
    assert NCollection.NCollection_Array1[float] is NCollection.NCollection_Array1__double
    assert NCollection.NCollection_Array1[float32] is not NCollection.NCollection_Array1[float]


def test_a_32bit_array_built_generically_is_what_OCCT_takes():
    """The generic spelling is only a lookup; the bound class does the C++ work (rounding, the signature match)."""
    from nanocct.NCollection import float32
    from nanocct.Poly import Poly_Triangulation
    normals = NCollection.NCollection_HArray1[float32](1, 9, 0.5)
    normals.SetValue(1, 0.1)
    assert normals.Value(1) == 0.10000000149011612                       # C++ float, not double
    tri = Poly_Triangulation(3, 1, False, False)
    tri.SetNormals(normals)
    assert tri.HasNormals() is True
    with pytest.raises(TypeError):
        tri.SetNormals(NCollection.NCollection_HArray1[float](1, 9, 0.5))  # a double array is another class


def test_a_cxx_name_in_the_brackets_names_the_python_spelling():
    """NCollection_Array1['double'] used to say "not bound by nanocct", although Array1<double> is bound (as [float])."""
    with pytest.raises(TypeError, match=r"Python types, not C\+\+ names -- float for C\+\+ double"):
        NCollection.NCollection_Array1["double"]
    with pytest.raises(TypeError, match=r"float32 for C\+\+ float"):
        NCollection.NCollection_Array1["float"]
    with pytest.raises(TypeError, match=r"Python types, not C\+\+ names$"):
        NCollection.NCollection_Array1["gp_Pnt"]                          # no hint to give


def test_a_static_const_data_member_is_a_read_only_class_property():
    """R-STATIC-DATA (2026-09-30): `static constexpr size_t THE_DEFAULT_BLOCK_SIZE = 1024 * 12;` is readable on the class
    and cannot be replaced from Python; until then static data members were dropped without a report line."""
    alloc = NCollection.NCollection_IncAllocator
    assert alloc.THE_DEFAULT_BLOCK_SIZE == 1024 * 12
    with pytest.raises(AttributeError):
        alloc.THE_DEFAULT_BLOCK_SIZE = 1
    assert alloc.THE_DEFAULT_BLOCK_SIZE == 1024 * 12


def test_h_collections_pass_as_transient_across_toolkits():
    """The multiple-inheritance registry (NCollection_HArray1<T> : Array1<T>, Standard_Transient) was one per extension
    module: an H-type bound by _TKMath was refused by every other toolkit where a handle<Standard_Transient> is expected
    (2026-09-30). One registry now, shared through the nanocct package -- both directions, three toolkits."""
    import nanocct.all  # noqa: F401  every toolkit, so the H-types come from their own modules
    from nanocct.Interface import Interface_EntityIterator
    from nanocct.Standard import Standard_Transient
    arr = NCollection.NCollection_HArray1[int](1, 3)            # bound by _TKMath
    arr.SetValue(2, 42)
    seq = NCollection.NCollection_Sequence[Standard_Transient]()   # bound by _TKernel
    seq.Append(arr)
    back = seq.Value(1)                                          # handle<Standard_Transient> back from _TKernel
    assert back is arr and back.Value(2) == 42
    it = Interface_EntityIterator()                              # _TKXSBase
    it.AddItem(NCollection.NCollection_HSequence[int]())         # bound by _TKernel
    it.AddItem(arr)
    assert it.NbEntities() == 2


def test_h_collections_survive_occt_down_cast():
    """OCCT's occ::down_cast (a dynamic_cast) in another library returned null for an H-array created by nanocct: every
    library has its own RTTI copy of a template instance, and libc++ on macOS arm64 compared nanocct's (compiled with
    hidden visibility) by address (2026-09-30). IGESBasic_HArray1OfHArray1OfInteger stores Transients and down-casts in
    Value() -- the same cast after which StepToTopoDS dereferenced the null handle."""
    from nanocct.IGESBasic import IGESBasic_HArray1OfHArray1OfInteger
    arr = NCollection.NCollection_HArray1[int](1, 3)
    arr.SetValue(2, 42)
    lists = IGESBasic_HArray1OfHArray1OfInteger(1, 1)
    lists.SetValue(1, arr)
    back = lists.Value(1)
    assert back is arr and back.Value(2) == 42


def test_assign_returns_self():
    """R-CAST: NCollection_UtfString::Assign() returns *this, a member of an instantiated template: the same object."""
    text = NCollection.NCollection_String("a")
    assert text.Assign(NCollection.NCollection_String("bc")) is text
    assert text.ToCString() == "bc"


def test_a_handle_element_takes_none_the_null_handle():
    """R-HANDLE in the hand-written binders (nanocct::elem_arg): an element, key or value of handle type takes None, as
    C++ stores a null handle there (StepToTopoDS_TranslateFace's GTest puts nullptr into an HArray1 of primitives); an
    element of any other type still refuses it."""
    T = Standard.Standard_Transient
    array = NCollection.NCollection_HArray1[T](1, 2)
    array.SetValue(1, None)
    array.SetValue(2, T())
    assert array.Value(1) is None and array.Value(2) is not None
    seq = NCollection.NCollection_Sequence[T]()
    seq.Append(None)
    assert seq.Length() == 1 and seq.Value(1) is None
    lst = NCollection.NCollection_List[T]()
    lst.Append(None)
    assert lst.Size() == 1 and lst.First() is None
    data = NCollection.NCollection_DataMap[int, T]()
    data.Bind(1, None)
    assert data.IsBound(1) is True and data.Find(1) is None
    keys = NCollection.NCollection_IndexedMap[T]()
    assert keys.Add(None) == 1 and keys.Contains(None) is True and keys.FindKey(1) is None
    ints = NCollection.NCollection_Array1[int](1, 1)
    with pytest.raises(TypeError):
        ints.SetValue(1, None)
