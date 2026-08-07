# CPython subscript specializations

This directory proves all seven `BINARY_OP_SUBSCR` backends in CPython
3.15.0b4. Six are direct:

- exact-list, exact-tuple, compact-ASCII-string, and general-Unicode indexing
  by an exact compact integer;
- dictionary lookup when `mp_subscript` is exactly `_PyDict_Subscript`;
- exact-list slicing by a slice object.

The seventh, `BINARY_OP_SUBSCR_GETITEM`, is hybrid. It reads a cached exact
Python `__getitem__` function from the current heap type, checks the function
version and interpreter stack space, initializes two frame locals, and pushes
the new Python frame.

`Subscript.v` gives one generic binary-subscript semantics and an indexed
specialized semantics. It models negative list indices, nonnegative tuple and
string bounds, the 128-entry ASCII singleton table, and successful or raised
results from dictionary and list-slice helpers. Reference counting,
allocation failure, free-threaded retry behavior, tracing, Tier 2/JIT,
signals, and helper internals remain outside the current proof profile.

`SubscriptGetitem.v` separately models generic descriptor-selected
`__getitem__` execution, the per-type specialization cache, PEP 523 and
function-version guards, frame transfer, deoptimization, and the semantic
cache invariant. It proves the three conditional-refinement obligations and
also proves a counterexample: matching runtime function versions are
insufficient when the cached pointer did not originate from current generic
lookup.

The Python backend validates every expanded macro part, guard condition and
stack offset, fast-uop input/output, trusted contract, and runtime-effect
classification before selecting one of the six Rocq constructors. It also
checks the `NB_SUBSCR` installation paths in `_Py_Specialize_BinaryOp`.
In particular, `BINARY_OP_SUBSCR_USTR_INT` must come from the negative
`PyUnicode_IS_COMPACT_ASCII(lhs)` branch; changing that provenance is a build
failure.

For `GETITEM`, a dedicated extractor joins four CPython sources. It checks
`_PyType_LookupRefAndVersion`, exact-Python-function/SIMPLE_FUNCTION/arity-two
selection and the installation call; both writes performed by
`_PyType_CacheGetItemForSpecialization`; the pointer/version reads and full
frame-push macro; both type/MRO cache-pointer clearing sites; recursive
subclass invalidation; and all critical function-version mutators. The
generated Rocq interface leaves only cache-invalidation semantic adequacy and
frame-call equivalence as explicit hybrid contracts. Free-threaded behavior
remains excluded.

Each generated module proves guard sufficiency, guarded refinement, deopt
preservation, and conditional dispatch refinement. `SubscriptCRISProof.v`
lifts all seven generated dispatch equalities to the family-level theorem
`SubscriptCRISProof.subscript_ctx_refines`.

Run the end-to-end drift and proof gate with:

```sh
make check-cpython-subscript CPYTHON_ROOT=/path/to/cpython
```

The checked-in `CPython315SubscriptGetitemConstruction.json` schema-2 report
is the cross-file drift certificate for the hybrid backend. It records the
rejection return, lock boundaries, success-guarded pointer/version writes,
final return, free-threaded preprocessor context, and heap-type-guarded
invalidation clears. Mutation tests move each critical write or clear out of
its required branch and verify that extraction rejects the changed source.
