# CPython control-flow specializations

This end-to-end cluster covers CPython 3.15.0b4
`JUMP_BACKWARD_NO_JIT`, `JUMP_BACKWARD_JIT`, `RESUME_CHECK`, and
`RESUME_CHECK_JIT`.

`ControlFlow.v` defines the logical state and generic/specialized semantics.
The generated construction certificate joins installer provenance to the
expanded bytecode macros and shared `_JIT` uop. Four generated opcode modules
instantiate the common conditional-refinement interface, and
`ControlFlowCRISProof.v` lifts their result equality to CRIS contextual
refinement.

The automatic prover selects `control-flow.backward-transfer.v1` or
`control-flow.resume-maintenance.v1` from installer branch facts, typed guards,
periodic/JIT effects, and macro shape. Opcode and uop spellings are not
semantic selectors.

The proof boundary is explicit. Periodic exceptions and RESUME deoptimization
conditions are modeled. Backward-jump bytecode validity is carried by the
indexed installed input. Tier-2 tracing/executor entry is represented by a
`JitOracle` whose contract requires the same observable outcome as continued
tier-1 generic execution. Internal JIT counters, free-threaded behavior, and
Emscripten signal mechanics remain trusted or excluded at this stage.

Build and drift-check with:

```sh
make check-cpython-control-flow CPYTHON_ROOT=/path/to/cpython
```
