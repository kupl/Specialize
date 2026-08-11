From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallEx.
From CRIS.cpython_call.generated Require Import CallExConstructionExtracted__artifact_76f760525a0f9f9fafd1.

Module CallExHdr.
  Import CPythonCallEx CallExConstructionExtracted__artifact_76f760525a0f9f9fafd1.

  Definition non_py_general :=
    fnsig "CPython.CALL_EX_NON_PY_GENERAL.dispatch"
      (fntyp NonPyInstalledInput ExOutcome).
End CallExHdr.
