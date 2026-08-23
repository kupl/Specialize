From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallPurpose.
From CRIS.cpython_call.generated Require Import
  CallPurposeConstructionExtracted__artifact_f920154d3a1ea9a69aea.

Module CallPurposeHdr.
  Import CPythonCallPurpose CallPurposeConstructionExtracted__artifact_f920154d3a1ea9a69aea.

  Definition builtin_class :=
    fnsig "CPython.CALL_BUILTIN_CLASS.dispatch"
      (fntyp (InstalledInput CallBuiltinClass) PurposeOutcome).
  Definition isinstance :=
    fnsig "CPython.CALL_ISINSTANCE.dispatch"
      (fntyp (InstalledInput CallIsInstance) PurposeOutcome).
  Definition list_append :=
    fnsig "CPython.CALL_LIST_APPEND.dispatch"
      (fntyp (InstalledInput CallListAppend) PurposeOutcome).
End CallPurposeHdr.
