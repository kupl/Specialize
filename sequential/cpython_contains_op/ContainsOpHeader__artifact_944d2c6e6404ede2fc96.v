From CRIS.common Require Import CRIS.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_944d2c6e6404ede2fc96.

Module ContainsOpHdr.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_944d2c6e6404ede2fc96.

  Definition dict :=
    fnsig "CPython.CONTAINS_OP_DICT.dispatch"
      (fntyp (InstalledInput ContainsDict) Outcome).
  Definition set :=
    fnsig "CPython.CONTAINS_OP_SET.dispatch"
      (fntyp (InstalledInput ContainsSet) Outcome).
End ContainsOpHdr.
