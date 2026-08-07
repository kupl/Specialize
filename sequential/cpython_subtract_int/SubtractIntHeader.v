From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Module SubtractIntHdr.
  Import CPythonAddInt.

  Definition run :=
    fnsig "CPython.BINARY_OP_SUBTRACT_INT.dispatch" (fntyp State Outcome).
End SubtractIntHdr.
