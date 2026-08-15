From CRIS.common Require Import CRIS.
From CRIS.cpython_compare_op Require Import CompareOp.
From CRIS.cpython_compare_op.generated Require Import
  CompareOpInstallationExtracted__artifact_080c84e77438760c6721.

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
      (fntyp CompareOpInstallationExtracted__artifact_080c84e77438760c6721.InstalledStringInput Outcome).
End CompareOpHdr.
