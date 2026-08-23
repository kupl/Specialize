From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_e97e5b16e7896c5722d4.

Module CallExHdr.
  Import CPythonCallEx CallExConstructionExtracted__artifact_e97e5b16e7896c5722d4.

  Definition non_py_general :=
    fnsig "CPython.CALL_EX_NON_PY_GENERAL.dispatch"
      (fntyp NonPyInstalledInput ExOutcome).
End CallExHdr.
