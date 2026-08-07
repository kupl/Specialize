From CRIS.common Require Import CRIS.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Module UnpackHdr.
  Import CPythonUnpackTuple.

  Definition tuple :=
    fnsig "CPython.UNPACK_SEQUENCE_TUPLE.dispatch"
      (fntyp (nat * State) Outcome).
  Definition list :=
    fnsig "CPython.UNPACK_SEQUENCE_LIST.dispatch"
      (fntyp (nat * State) Outcome).
  Definition two_tuple :=
    fnsig "CPython.UNPACK_SEQUENCE_TWO_TUPLE.dispatch"
      (fntyp State Outcome).
End UnpackHdr.
