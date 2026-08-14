From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_f11f71dde1a77fa5cef5.

Module CallExHdr.
  Import CPythonCallEx CallExConstructionExtracted__artifact_f11f71dde1a77fa5cef5.

  Definition non_py_general :=
    fnsig "CPython.CALL_EX_NON_PY_GENERAL.dispatch"
      (fntyp NonPyInstalledInput ExOutcome).
End CallExHdr.
