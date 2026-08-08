# CPython `STORE_SUBSCR` specialization proof

This directory models and proves CPython 3.15.0b4's
`STORE_SUBSCR_LIST_INT` and `STORE_SUBSCR_DICT` rules end to end.

`StoreSubscr.v` gives an outcome-bearing logical semantics for generic
`PyObject_SetItem`, direct exact-list mutation, the dict assignment helper,
guard failure/deoptimization, Python exceptions, and alias-visible container
updates. It proves guard sufficiency, guarded refinement, deopt preservation,
and conditional dispatch refinement. List subclasses carry an explicit custom
assignment behavior so exact-container guard deletion can be observed without
executing an unsafe C projection. It also proves an important contrast
with `BINARY_OP_ADD_INT`: an `int` subclass index follows
`_PyNumber_Index`'s direct `PyLong_Check` path, so the modeled weakened
exactness guard, while retaining compactness, agrees with generic list
assignment for every state accepted by the weakened guard.

The construction extractor joins `_Py_Specialize_StoreSubscr` with generic
`_STORE_SUBSCR` and both execution uops. It checks installer provenance,
generic cleanup/error order, list lock/bounds/update behavior, and dict helper
error propagation. The generated certificate explicitly leaves two semantic
contracts trusted: direct exact-list replacement versus `PyObject_SetItem`,
and `_PyDict_SetItem_Take2` versus `_PyDict_StoreSubscript` dispatch. Reference
ownership, allocation failure, free-threaded interference, tracing/profiling,
Tier 2/JIT, and signals remain outside this profile.

The structure-driven `mutation.store-subscr-direct.v1` template selects the
list and dict variants from installer branch facts, typed guards, direct
mutation features, stack/effect protocols, and trusted boundaries. Opcode and
uop spellings are provenance only. Its generated modules instantiate the
shared conditional specialization theorem, and
`StoreSubscrCRISProof.store_subscr_ctx_refines` lifts both dispatch results to
CRIS contextual refinement. Guard/action/effect and construction-evidence
mutation tests fail closed, while opcode/uop alpha-renaming preserves the
template binding and artifact route.

Run:

```sh
make generate-cpython-store-subscr CPYTHON_ROOT=../cpython-3.15.0b4
make check-cpython-store-subscr CPYTHON_ROOT=../cpython-3.15.0b4
```
