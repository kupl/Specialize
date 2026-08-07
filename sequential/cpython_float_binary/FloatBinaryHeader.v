From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Module FloatBinaryHdr.
  Import CPythonAddInt.

  Definition add :=
    fnsig "CPython.BINARY_OP_ADD_FLOAT.dispatch" (fntyp State Outcome).
  Definition multiply :=
    fnsig "CPython.BINARY_OP_MULTIPLY_FLOAT.dispatch" (fntyp State Outcome).
  Definition subtract :=
    fnsig "CPython.BINARY_OP_SUBTRACT_FLOAT.dispatch" (fntyp State Outcome).
End FloatBinaryHdr.
