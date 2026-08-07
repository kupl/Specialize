# CPython `LOAD_GLOBAL` specialization proof

This directory models and proves CPython 3.15.0b4's
`LOAD_GLOBAL_MODULE` and `LOAD_GLOBAL_BUILTIN` rules end to end.

`LoadGlobal.v` models ordered globals-then-builtins lookup, exact dictionaries,
keys versions, cached entry indices, conditional NULL pushing, guard failure,
and deoptimization. The refinement proof deliberately requires a cache
construction relation: matching dictionary versions and reading a non-null
entry do not by themselves prove that the entry denotes the bytecode name.
`version_without_index_provenance_is_unsound` is a concrete Rocq
counterexample to that weaker claim.

The construction extractor joins `specialize_load_global_lock_held`,
`_PyLoadGlobalCache`, generic `_LOAD_GLOBAL`, and both specialized execution
paths. It distinguishes the two writes to `index` and
`module_keys_version` by installation target, checks the module-present versus
module-absent selector, and connects every written cache word to the uop that
reads its offset. The generated `InstalledInput` retains an explicit hybrid
contract for dictionary-version invalidation and name/index provenance; those
semantic properties are not derivable from C syntax alone.

The generated opcode backends instantiate the shared conditional
specialization theorem. `LoadGlobalCRISProof.load_global_ctx_refines` then
lifts both dispatch functions to CRIS contextual refinement.

Run:

```sh
make generate-cpython-load-global CPYTHON_ROOT=../cpython-3.15.0b4
make check-cpython-load-global CPYTHON_ROOT=../cpython-3.15.0b4
```
