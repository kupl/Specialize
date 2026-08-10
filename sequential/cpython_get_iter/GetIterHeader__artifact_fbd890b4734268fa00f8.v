From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import GetIter.
From CRIS.cpython_get_iter.generated Require Import
  GetIterConstructionExtracted__artifact_fbd890b4734268fa00f8.

Module GetIterHdr.
  Import CPythonGetIter GetIterConstructionExtracted__artifact_fbd890b4734268fa00f8.

  Definition self :=
    fnsig "CPython.GET_ITER_SELF.dispatch"
      (fntyp (InstalledInput IterSelf) Outcome).
  Definition virtual :=
    fnsig "CPython.GET_ITER_VIRTUAL.dispatch"
      (fntyp (InstalledInput IterVirtual) Outcome).
End GetIterHdr.
