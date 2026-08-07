# CPython specialized `UNPACK_SEQUENCE` family

This case study targets CPython **v3.15.0b4**
(`0a6fa6274a6c0ab38758302e85e1625920dbd2ad`) and proves all three specialized
members of the family:

- `UNPACK_SEQUENCE_TUPLE` checks exact tuple type and dynamic arity;
- `UNPACK_SEQUENCE_LIST` checks exact list type, object locking, and arity;
- `UNPACK_SEQUENCE_TWO_TUPLE` checks exact tuple type and fixed arity two.

The specialization IR records every `EXIT_IF`/`DEOPT_IF`, full fast-uop token
bodies, and explicit direct-item trusted contracts. A separate extractor reads
`_Py_Specialize_UnpackSequence` in `Python/specialize.c`, verifies that arity
mismatches return before installation, and emits the source-derived theorem
that `UNPACK_SEQUENCE_TWO_TUPLE` is installed only for bytecode operand 2.

`UnpackSequenceTuple.v` supplies shared generic semantics and logical contracts.
The three generated opcode modules derive guard sufficiency, guarded refinement,
deoptimization preservation, and conditional dispatch refinement. Finally,
`UnpackCRISProof.v` proves
`UnpackCRISProof.unpack_sequence_ctx_refines` for all three entry points.

The model distinguishes exact tuples from tuple subclasses. Generic unpacking
of a subclass may run an overridden iterator, while the direct fast path reads
physical tuple items. `weakened_tuple_guard_is_unsound` is a concrete
counterexample to accepting subclasses.

Generate and check the case with:

```sh
make generate-cpython-unpack-sequence CPYTHON_ROOT=/path/to/cpython
make check-cpython-unpack-sequence CPYTHON_ROOT=/path/to/cpython
```

Reference counting, allocation failure, free-threaded mode, tracing,
Tier 2/JIT, and signals remain outside the current model.
