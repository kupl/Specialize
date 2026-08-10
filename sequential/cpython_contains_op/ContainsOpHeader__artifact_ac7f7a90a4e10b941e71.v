From CRIS.common Require Import CRIS.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_ac7f7a90a4e10b941e71.

Module ContainsOpHdr.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_ac7f7a90a4e10b941e71.

  Definition dict :=
    fnsig "CPython.CONTAINS_OP_DICT.dispatch"
      (fntyp (InstalledInput ContainsDict) Outcome).
  Definition set :=
    fnsig "CPython.CONTAINS_OP_SET.dispatch"
      (fntyp (InstalledInput ContainsSet) Outcome).
End ContainsOpHdr.
