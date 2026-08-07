From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Module MultiplyIntHdr.
  Import CPythonAddInt.

  Definition run :=
    fnsig "CPython.BINARY_OP_MULTIPLY_INT.dispatch" (fntyp State Outcome).
End MultiplyIntHdr.
