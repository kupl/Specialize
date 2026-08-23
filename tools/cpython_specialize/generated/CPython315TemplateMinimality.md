# Historical template minimality and typed-terminal migration review

Production proof selection is superseded by the three-production typed effect grammar. The 49 catalog entries are renderer-routing terminals, not extraction profiles or proof templates.

| Singleton template | Decision | Independent semantic reason | Meta-template |
|---|---|---|---|
| `binary.descriptor-table-dispatch.v1` | retain | ordered reflected/in-place descriptor-table dispatch has selector ordering and NotImplemented fallback absent from pure binary schemas | `meta.ordered-tagged-protocol-dispatch.v1` |
| `call.cached-init-frame-entry.v1` | retain | allocation plus cached __init__ frame entry has a two-stage object/init observation and allocation-failure boundary | `meta.frame-entry-specialization.v1` |
| `call.extended-non-python-direct.v1` | retain | CALL_FUNCTION_EX normalizes tuple/dict operands and uses direct PyObject call with periodic-check effects rather than vectorcall | `unassigned` |
| `call.keyword-non-python-vectorcall.v1` | retain | keyword vectorcall carries kwnames and has consuming/non-consuming stack and exception variants | `unassigned` |
| `call.keyword-python-frame-entry.v1` | retain | direct Python keyword binding and guarded frame entry are not a non-Python vectorcall action | `meta.frame-entry-specialization.v1` |
| `call.non-python-general-vectorcall.v1` | retain | general non-Python vectorcall has no keyword tuple or extended-call tuple/dict normalization | `unassigned` |
| `sequence.unpack-exact-list.v1` | retain | list element access requires object lock/unlock and a DEOPT_IF arity boundary | `meta.pure-guarded-operation.v1` |
| `sequence.unpack-exact-tuple.v1` | retain | dynamic tuple unpack uses reverse-oparg iteration and an EXIT_IF boundary in this pinned source | `meta.pure-guarded-operation.v1` |
| `sequence.unpack-exact-two-tuple.v1` | retain | fixed arity two-tuple unpack asserts oparg=2 and uses two direct item reads, not a dynamic loop | `meta.pure-guarded-operation.v1` |
| `subscript.python-getitem-frame.v1` | retain | Python __getitem__ specialization crosses descriptor lookup, argument binding, and direct frame-entry observations | `meta.frame-entry-specialization.v1` |
| `truthiness.type-version-always-true.v1` | retain | truthiness depends on a cached type version and absence of boolean/length slots, unlike exact-value truthiness | `meta.versioned-cache-specialization.v1` |

The singleton table below is retained as a historical P2 review. Identity-erased duplicate analysis is intentionally not applied to compact renderer terminals because they have no proof-schema selection authority.

The exact list/tuple templates share the pure guarded-operation meta-proof but retain real lock, value-domain, arity-loop, and exit-boundary differences. The non-Python, keyword, and extended CALL templates retain different vectorcall/PyObject_Call, binding, stack, exception, and frame-entry protocols.

Contract provenance identities and provenance-free semantic schema identities are reported separately. The post-development held-out/RQ3 merge experiment was skipped by explicit user scope and supports no transfer claim.
