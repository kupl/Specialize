From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_d7ecf20e625b1ab8b0ac.

Module CallExHdr.
  Import CPythonCallEx CallExConstructionExtracted__artifact_d7ecf20e625b1ab8b0ac.

  Definition non_py_general :=
    fnsig "CPython.CALL_EX_NON_PY_GENERAL.dispatch"
      (fntyp NonPyInstalledInput ExOutcome).
End CallExHdr.
