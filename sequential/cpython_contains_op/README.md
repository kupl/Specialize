# CPython `CONTAINS_OP` specialization proof

This directory models and proves CPython 3.15.0b4's `CONTAINS_OP_DICT` and
`CONTAINS_OP_SET` rules end to end.

The source extractor joins `_Py_Specialize_ContainsOp`, generic
`PySequence_Contains`, both specialized uops, the exact built-in type sequence
tables, and the direct helper wrappers. In particular, it checks that dict and
frozendict share `dict_contains`, while set and frozenset share `set_contains`,
which delegates to `_PySet_Contains`. Both fast and generic paths preserve
`ERROR_NO_POP` and apply the same `oparg` result inversion.

`ContainsOp.v` models successful and exceptional membership outcomes,
deoptimization, and protocol overrides. Exact built-in guards refine the
generic path. A concrete dictionary-subclass counterexample shows why
weakening the guard can expose a different `__contains__` result than a raw
dict-layout fast path.

`ContainsOpCRISProof.contains_op_ctx_refines` lifts both generated dispatch
functions to CRIS contextual refinement.

The structure-driven `membership.exact-container-direct.v1` template selects
the dict and set routes from ordered installer facts, exact-family guards,
typed direct-helper features, stack cleanup, boolean inversion, and Python
exception effects. Opcode and uop spellings are provenance only. Source
protocol, helper, guard, action, effect, and trusted-contract mutations fail
closed, while alpha-renaming preserves the template and artifact binding.

Run:

```sh
make generate-cpython-contains-op CPYTHON_ROOT=../cpython-3.15.0b4
make check-cpython-contains-op CPYTHON_ROOT=../cpython-3.15.0b4
```
