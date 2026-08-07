# CPython unicode-add specialization proof

This directory models and proves CPython 3.15.0b4's
`BINARY_OP_ADD_UNICODE` and `BINARY_OP_INPLACE_ADD_UNICODE` specializations.
The source certificate joins the `NB_ADD`/`NB_INPLACE_ADD` installer arms,
exact-unicode execution guards, `_PyEval_BinaryOps`, `PyNumber_Add`,
`PyNumber_InPlaceAdd`, the unicode sequence table, and the
`PyUnicode_Concat`/`PyUnicode_Append` helpers.

The in-place specialization is deliberately verified through the following
`STORE_FAST`. Its uop clears the target local before calling
`PyUnicode_Append`, so the intermediate machine state is not equal to the
generic `BINARY_OP` state. The installer proves that the next instruction is
`STORE_FAST` and that its target local aliases the left operand; after that
store, the specialized and generic executions have the same modeled
observation.

`PyUnicode_Concat` and `PyUnicode_Append` character-result/error behavior and
the ownership-sensitive alias behavior of append remain explicit trusted
contracts. Reference-count mechanics, free-threaded interference,
tracing/profiling, Tier 2/JIT, and signals are outside the current profile.
A concrete Rocq counterexample proves that weakening exact-unicode to a
unicode-subclass guard is unsound because the generic protocol may dispatch
user-defined behavior.

The automatic pipeline selects both rules with the name-independent
`binary.unicode-add-exact.v1` template. Its variants keep the plain
one-instruction result observation separate from the in-place
append-plus-`STORE_FAST` observation. Opcode/uop alpha-renaming preserves the
selection, while helper, alias guard, exception effect, observation protocol,
and trusted-contract mutations are rejected fail-closed.
