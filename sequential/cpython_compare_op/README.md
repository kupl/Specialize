# CPython `COMPARE_OP` specializations

This case study connects three CPython 3.15 specialization rules to one CRIS
contextual-refinement proof:

- `COMPARE_OP_INT`
- `COMPARE_OP_FLOAT`
- `COMPARE_OP_STR`

The generated `*Extracted.v` modules bind source-extracted guards, direct
uops, deoptimization targets, and installation selectors to the logical
model in `CompareOp.v`. `CompareOpCRISProof.v` then proves the specialized
module contextually refines the generic module for all three entry points.

String specialization is valid only for equality and inequality selectors.
The installation-certificate generator normalizes the false branch of
`cmp != Py_EQ && cmp != Py_NE`, proves it implies the Rocq selector invariant,
and packages the state as `InstalledStringInput`. The CRIS entry point consumes
that generated certificate directly rather than accepting an unrelated
hand-supplied `CertifiedInput CString` proof.
