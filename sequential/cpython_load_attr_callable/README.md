# Callable `LOAD_ATTR` specializations

This directory is the hybrid-verification case study for CPython 3.15's
`LOAD_ATTR_PROPERTY` and `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN` specializations.

The generator connects two CPython sources:

- `Python/bytecodes.c`: execution guards, inline-cache reads, and fast action;
- `Python/specialize.c`: descriptor classification and inline-cache writes.

It also checks the physical `_PyLoadMethodCache` layout declared in
`Include/internal/pycore_code.h`. The generated Rocq modules then prove guard
sufficiency, guarded refinement, deoptimization preservation, and dispatch
equivalence. `LoadAttrCallableCRISProof.v` lifts both rules to one CRIS module
contextual-refinement theorem.

The explicit trusted contract is descriptor analysis plus type/function
version invalidation: if the guarded type version still matches, generic
attribute lookup selects the same Python function cached by specialization.
Reference counting, allocation failure, free-threaded execution, tracing,
Tier 2/JIT, and signals remain outside this initial model.
