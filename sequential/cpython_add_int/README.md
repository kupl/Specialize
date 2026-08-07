# CPython `BINARY_OP_ADD_INT`

This is the first hand-written opcode-specialization case study for CRIS.  It
targets CPython **v3.15.0b4** (`0a6fa6274a6c0ab38758302e85e1625920dbd2ad`).

Relevant implementation points in that version:

- `Python/bytecodes.c`: `_GUARD_TOS_INT` and `_GUARD_NOS_INT` use
  `_PyLong_CheckExactAndCompact`; `BINARY_OP_ADD_INT` combines both guards with
  `_BINARY_OP_ADD_INT`.
- `_BINARY_OP_ADD_INT` calls `_PyCompactLong_Add`.
- `Objects/longobject.c`: `_PyCompactLong_Add` asserts compact inputs and
  returns their mathematical sum.  The logical model calls this boundary
  `trusted_PyCompactLong_Add`; its correspondence to C is trusted for now.

`BinaryOpAddInt.v` proves:

- exact-int guard sufficiency;
- fast-path refinement of generic addition when the guard succeeds;
- preservation when guard failure deoptimizes and re-enters the generic path;
- a concrete counterexample for a guard weakened to accept `int` subclasses.

The initial model excludes reference counting, allocation failure,
free-threaded mode, tracing/profiling, Tier 2/JIT, signals, and automatic
verification of C helper implementations.

The local `contextual_refinement` is deterministic one-step observation
inclusion. `AddIntGeneric.v` and `AddIntSpecialized.v` expose the generic and
generated dispatch semantics as CRIS modules. `AddIntCRISProof.v` lifts the
generated guard-hit/deoptimization result to the actual CRIS theorem
`ctx_refines AddIntSpecialized.t AddIntGeneric.t`.

## Automatic extraction vertical slice

`tools/cpython_specialize` consumes CPython's own
`Tools/cases_generator/analyzer.py` representation rather than reparsing the C
DSL.  For `BINARY_OP_ADD_INT` it extracts the expanded uop sequence, stack
effects, exact-and-compact guards, `_PyCompactLong_Add` call, trusted-contract
obligation, and `BINARY_OP` deopt edge.  It emits:

- `generated/BinaryOpAddInt.json`: versioned specialization IR;
- `generated/BinaryOpAddIntExtracted.v`: executable Rocq guard and fast path,
  deoptimization-aware dispatch, plus oracle-equivalence and refinement
  proofs.

Re-generate and verify checked-in artifacts with:

```sh
make generate-cpython-add-int CPYTHON_ROOT=/path/to/cpython
make check-cpython-add-int CPYTHON_ROOT=/path/to/cpython
```

The check target runs extractor unit tests, rejects drift in both generated
files, and compiles the final CRIS `ctx_refines` theorem. The current trusted
boundary remains the hand-written meaning of CPython values, generic addition,
and `_PyCompactLong_Add`; later opcode backends should reuse the versioned IR
while supplying their own generic semantics and explicit helper contracts.
