# CPython specialization template generality

Report ID: `6e10ea2e940388b655e4e0254a85e14dca07b59ac3ac6f1947dc4228acf55212`  
Inventory run: `5dd542bae0a256c5ee8c098bd2cfc9d759a1b5ca7346860324a2c15a143511ac`  
Source: `3.15.0b4` / `0a6fa6274a6c0ab38758302e85e1625920dbd2ad`

## Summary

| Metric | Value |
|---|---:|
| Specialization rules | 91 |
| Unique templates | 38 |
| Singleton templates | 11 |
| One/two-member templates | 24 |
| Rules/templates | 2.39 |
| Contract selections | 260 |
| Unique exact contract IDs | 243 |
| Unique semantic contract schemas | 81 |
| Exact bundles | 86 |
| Singleton exact bundles | 83 |
| Normalized bundles | 51 |
| Singleton normalized bundles | 30 |
| Manual semantic LOC | 756 |
| Proof theorem instances | 91 |

Normalization treats predicate values as semantic parameters and removes exact contract IDs, source contracts, and provenance. Predicate subject/relation slots, semantic boundary, ordering, and exclusions remain part of the schema.

## Template details

| Template | Rules | Manual semantic LOC | Contract selections | Semantic schemas | Theorem instances |
|---|---:|---:|---:|---:|---:|
| binary.descriptor-table-dispatch.v1 | 1 | 20 | 3 | 3 | 1 |
| binary.unicode-add-exact.v1 | 2 | 25 | 7 | 4 | 2 |
| call.cached-init-frame-entry.v1 | 1 | 17 | 2 | 2 | 1 |
| call.exact-builtin-class-one-arg.v1 | 3 | 17 | 3 | 1 | 3 |
| call.exact-cfunction-fastcall.v1 | 2 | 22 | 4 | 2 | 2 |
| call.exact-method-descriptor.v1 | 4 | 26 | 8 | 2 | 4 |
| call.extended-non-python-direct.v1 | 1 | 19 | 5 | 5 | 1 |
| call.fixed-purpose-native-one-arg.v1 | 2 | 17 | 2 | 2 | 2 |
| call.fixed-purpose-observable-completion.v1 | 3 | 24 | 9 | 4 | 3 |
| call.frame-entry-missing-recursion-guard.v1 | 2 | 22 | 10 | 5 | 2 |
| call.keyword-non-python-vectorcall.v1 | 1 | 19 | 5 | 5 | 1 |
| call.keyword-python-frame-entry.v1 | 1 | 22 | 5 | 5 | 1 |
| call.non-python-general-vectorcall.v1 | 1 | 17 | 3 | 3 | 1 |
| call.python-function-frame-entry.v1 | 4 | 26 | 20 | 5 | 4 |
| comparison.exact-value.v1 | 3 | 17 | 3 | 1 | 3 |
| control-flow.backward-transfer.v1 | 2 | 17 | 7 | 5 | 2 |
| control-flow.resume-maintenance.v1 | 2 | 17 | 8 | 5 | 2 |
| iterator.for-iter-tagged-dispatch.v1 | 5 | 23 | 15 | 4 | 5 |
| iterator.get-iter-ordered-marker.v1 | 2 | 17 | 4 | 2 | 2 |
| load-attr.callable-frame-entry.v1 | 2 | 17 | 8 | 4 | 2 |
| load-attr.class-descriptor-cache.v1 | 2 | 17 | 10 | 5 | 2 |
| load-attr.method-descriptor-cache.v1 | 5 | 26 | 23 | 5 | 5 |
| load-attr.versioned-direct-cache.v1 | 4 | 22 | 15 | 7 | 4 |
| load-global.ordered-cache-lookup.v1 | 2 | 17 | 8 | 4 | 2 |
| load-super-attr.compiler-certified-context.v1 | 2 | 17 | 7 | 4 | 2 |
| membership.exact-container-direct.v1 | 2 | 17 | 6 | 3 | 2 |
| mutation.store-subscr-direct.v1 | 2 | 17 | 8 | 4 | 2 |
| pure.exact-compact-int-binary.v1 | 3 | 24 | 3 | 1 | 3 |
| pure.exact-float-binary.v1 | 3 | 18 | 3 | 1 | 3 |
| send.ordered-dispatch.v1 | 3 | 17 | 12 | 4 | 3 |
| sequence.unpack-exact-list.v1 | 1 | 26 | 1 | 1 | 1 |
| sequence.unpack-exact-tuple.v1 | 1 | 25 | 1 | 1 | 1 |
| sequence.unpack-exact-two-tuple.v1 | 1 | 26 | 1 | 1 | 1 |
| store-attr.versioned-mutation.v1 | 3 | 17 | 15 | 5 | 3 |
| subscript.direct.v1 | 6 | 17 | 6 | 1 | 6 |
| subscript.python-getitem-frame.v1 | 1 | 17 | 3 | 3 | 1 |
| truthiness.exact-value.v1 | 5 | 17 | 5 | 1 | 5 |
| truthiness.type-version-always-true.v1 | 1 | 18 | 2 | 2 | 1 |

## Previous-run comparison

Status: `no-previous-run`  
Memorization risk: `not-assessed`

This diagnostic is evidence of reuse or a review warning; it is not by itself proof that a template was or was not overfit.
