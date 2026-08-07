# CPython `BINARY_OP_MULTIPLY_INT`

This case reuses the exact-compact-int state/value model and the parameterized
integer-binary Rocq backend introduced for `BINARY_OP_ADD_INT`. The extracted
guards are CPython's two `_PyLong_CheckExactAndCompact` checks and the trusted
helper boundary is `_PyCompactLong_Multiply` with allocation failure excluded.

`MultiplyIntCRISProof.multiply_int_ctx_refines` proves the specialized CRIS
module contextually refines the generic multiplication module.
