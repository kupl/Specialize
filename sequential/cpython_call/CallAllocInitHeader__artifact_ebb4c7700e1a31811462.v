From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInit.
From CRIS.cpython_call.generated Require Import CallAllocInitConstructionExtracted__artifact_ebb4c7700e1a31811462.
Module CallAllocInitHdr.
  Import CPythonCallAllocInit CallAllocInitConstructionExtracted__artifact_ebb4c7700e1a31811462.
  Definition run := fnsig "CPython.CALL_ALLOC_AND_ENTER_INIT.dispatch" (fntyp InstalledInput Outcome).
End CallAllocInitHdr.
