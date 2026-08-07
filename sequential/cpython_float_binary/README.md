# CPython exact-float `BINARY_OP` pattern

This directory is the first backend selected by the automatically generated
`CPython315Patterns.json` report. The report groups
`BINARY_OP_ADD_FLOAT`, `BINARY_OP_MULTIPLY_FLOAT`, and
`BINARY_OP_SUBTRACT_FLOAT` because their extracted family, two
`PyFloat_CheckExact` guards, stack protocol, exits, and direct-uop boundary
match.

`BinaryOpFloat.v` proves one operator-parameterized guard/refinement/deopt
schema and instantiates it for all three operations. The three generated
files retain their individual CPython source locations and direct-uop
contracts. `FloatBinaryCRISProof.float_binary_ctx_refines` then proves one
CRIS module containing all three specialized entry points refines the module
containing their generic semantics.

The abstract `VFloat Z` payload is not an IEEE-754 formalization. The
correspondence of each successful direct uop to the abstract operator remains
trusted, and `PyFloat_FromDouble` allocation failure is explicitly outside the
current proof profile.
