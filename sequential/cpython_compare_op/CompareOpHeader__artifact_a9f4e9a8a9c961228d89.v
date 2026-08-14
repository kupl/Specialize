From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import CompareOp.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpInstallationExtracted__artifact_a9f4e9a8a9c961228d89.

Module CompareOpHdr.
  Import CPythonCompareOp.

  Definition int :=
    fnsig "CPython.COMPARE_OP_INT.dispatch"
      (fntyp State Outcome).
  Definition float :=
    fnsig "CPython.COMPARE_OP_FLOAT.dispatch"
      (fntyp State Outcome).
  Definition string :=
    fnsig "CPython.COMPARE_OP_STR.dispatch"
      (fntyp CompareOpInstallationExtracted__artifact_a9f4e9a8a9c961228d89.InstalledStringInput Outcome).
End CompareOpHdr.
