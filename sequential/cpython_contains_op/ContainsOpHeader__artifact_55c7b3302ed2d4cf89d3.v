From CRIS.common Require Import CRIS.
From CRIS.cpython_contains_op Require Import ContainsOp.
From CRIS.cpython_contains_op.generated Require Import
  ContainsOpConstructionExtracted__artifact_55c7b3302ed2d4cf89d3.

Module ContainsOpHdr.
  Import CPythonContainsOp ContainsOpConstructionExtracted__artifact_55c7b3302ed2d4cf89d3.

  Definition dict :=
    fnsig "CPython.CONTAINS_OP_DICT.dispatch"
      (fntyp (InstalledInput ContainsDict) Outcome).
  Definition set :=
    fnsig "CPython.CONTAINS_OP_SET.dispatch"
      (fntyp (InstalledInput ContainsSet) Outcome).
End ContainsOpHdr.
