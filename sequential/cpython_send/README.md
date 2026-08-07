# CPython `SEND` specializations

This case study covers `SEND_GEN`, `SEND_VIRTUAL`, and `SEND_ASYNC_GEN` in
CPython 3.15.0b4.  The source construction extractor joins the ordered
`_Py_Specialize_Send` installer, generic `_SEND`, `GET_ITER`'s tagged marker,
and the compiler await path's explicit `PUSH_NULL`.

The logical semantics distinguishes yield, return/jump, Python exception, and
deoptimization.  It proves guard sufficiency, guarded contextual refinement,
deopt preservation, conditional dispatch refinement, and the CRIS theorem
`SendCRISProof.send_ctx_refines` for all three generated backends.
The automatic prover selects the common `send.ordered-dispatch.v1` structural
template from ordered installer fallthrough, marker provenance, guards,
stack/control effects, and the direct or expanded action shape rather than an
opcode name.

Two executable counterexamples explain the hybrid boundary.  The virtual
runtime guards do not establish that the current receiver owns
`_tp_iteritem`; the exact async-asend guard does not establish the NULL marker
that prevents generic `_SEND` from selecting its virtual branch.  These are
source-derived bytecode construction/protocol facts, not confirmed CPython
bugs.

The remaining trusted contracts relate generator frame resumption and the C
helpers (`_tp_iteritem`, `_PyIter_Send`, and `_PyAsyncGenASend_Send`) to their
outcome-bearing logical specifications.  Reference counting, allocation
failure, free-threaded execution, tracing/profiling, Tier 2/JIT, and signals
remain outside the initial profile.

Run the drift and proof gate with:

```sh
make check-cpython-send CPYTHON_ROOT=/path/to/cpython
```
