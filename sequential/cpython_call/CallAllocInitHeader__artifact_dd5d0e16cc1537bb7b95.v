From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInit.
From CRIS.cpython_call.generated Require Import CallAllocInitConstructionExtracted__artifact_dd5d0e16cc1537bb7b95.
Module CallAllocInitHdr.
  Import CPythonCallAllocInit CallAllocInitConstructionExtracted__artifact_dd5d0e16cc1537bb7b95.
  Definition run := fnsig "CPython.CALL_ALLOC_AND_ENTER_INIT.dispatch" (fntyp InstalledInput Outcome).
End CallAllocInitHdr.
