From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInit.
From CRIS.cpython_call.generated Require Import CallAllocInitConstructionExtracted__artifact_30722da33f92dcc790f6.
Module CallAllocInitHdr.
  Import CPythonCallAllocInit CallAllocInitConstructionExtracted__artifact_30722da33f92dcc790f6.
  Definition run := fnsig "CPython.CALL_ALLOC_AND_ENTER_INIT.dispatch" (fntyp InstalledInput Outcome).
End CallAllocInitHdr.
