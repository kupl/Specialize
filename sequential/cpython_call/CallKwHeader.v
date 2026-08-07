From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallKw.
From CRIS.cpython_call.generated Require Import CallKwConstructionExtracted.

Module CallKwHdr.
  Import CPythonCallKw CallKwConstructionExtracted.

  Definition py :=
    fnsig "CPython.CALL_KW_PY.dispatch"
      (fntyp PyInstalledInput KwOutcome).
  Definition non_py :=
    fnsig "CPython.CALL_KW_NON_PY.dispatch"
      (fntyp NonPyInstalledInput KwOutcome).
End CallKwHdr.
