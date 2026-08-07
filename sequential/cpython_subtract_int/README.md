# CPython `BINARY_OP_SUBTRACT_INT`

This case is generated through the same exact-compact-int family backend as
`BINARY_OP_ADD_INT` and `BINARY_OP_MULTIPLY_INT`. Its trusted helper contract
models `_PyCompactLong_Subtract` as mathematical subtraction with allocation
failure excluded.

`SubtractIntCRISProof.subtract_int_ctx_refines` is the final CRIS theorem.
