From CRIS.common Require Import CRIS.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Module AddIntHdr.
  Import CPythonAddInt.

  (** One interpreter dispatch step, exposed as a CRIS-callable function. *)
  Definition run :=
    fnsig "CPython.BINARY_OP_ADD_INT.dispatch" (fntyp State Outcome).
End AddIntHdr.
