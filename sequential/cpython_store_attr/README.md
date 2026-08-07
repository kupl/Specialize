# CPython `STORE_ATTR` CRIS proofs

This directory contains three end-to-end store specialization backends. They
join the following pieces of pinned CPython 3.15.0b4 source before generating
Rocq:

- `_Py_Specialize_StoreAttr`'s `OBJECT_SLOT` case and descriptor analysis;
- its `ABSENT` descriptor edge into `specialize_dict_access`, including the
  managed-inline versus materialized-dictionary routing decisions;
- cache writes in `specialize_dict_access_inline` and
  `specialize_dict_access_hint`;
- `_PyAttrCache`'s physical `version` and `index` layout;
- the runtime guards and writes of `STORE_ATTR_SLOT`,
  `STORE_ATTR_INSTANCE_VALUE`, and `STORE_ATTR_WITH_HINT`.

`StoreAttr.v` models generic attribute stores that may perform a raw slot
write, update an inline value, update an existing materialized-dictionary
entry, call a descriptor, execute user `__setattr__` code, or raise. Inline
insertion-order updates and dictionary modification notifications are modeled
as observable events. Each source-derived specialized rule writes only when
its runtime guard succeeds; a failed guard deoptimizes to the generic rule.

The source structure determines the cache and guard shape, but it does not by
itself prove the semantics of CPython's descriptor analysis, raw layout, name
stability, or recursive type-version invalidation. The three generated
installed-input records carry the appropriate residual routing premise
explicitly. Under those contracts,
`StoreAttrCRISProof.store_attr_ctx_refines` proves the extracted dispatch
for all three opcodes contextually refines the generic module. The theorem is
printed with only the standard CRIS axioms.

For `STORE_ATTR_INSTANCE_VALUE`, the extractor also records computed guard
stack offsets. This matters because `_LOCK_OBJECT` names its local formal
operand `value`, while macro composition shows that offset zero is the
attribute owner. The backend rejects source drift in this dataflow fact.

`version_and_lock_without_routing_contract_is_unsound` is a concrete
counterexample: matching runtime version and lock guards still permit a wrong
raw write if the generic route is actually a descriptor store. This isolates
the hybrid trusted boundary instead of silently assuming it.

Regenerate and verify the whole path with:

```sh
make generate-cpython-store-attr CPYTHON_ROOT=/path/to/cpython
make check-cpython-store-attr CPYTHON_ROOT=/path/to/cpython
```
