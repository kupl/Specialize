From CRIS.common Require Import CRIS.
From CRIS.cpython_get_iter Require Import GetIter.
From CRIS.cpython_get_iter.generated Require Import
  GetIterConstructionExtracted__artifact_68a17ce9595a98d48c45.

Module GetIterHdr.
  Import CPythonGetIter GetIterConstructionExtracted__artifact_68a17ce9595a98d48c45.

  Definition self :=
    fnsig "CPython.GET_ITER_SELF.dispatch"
      (fntyp (InstalledInput IterSelf) Outcome).
  Definition virtual :=
    fnsig "CPython.GET_ITER_VIRTUAL.dispatch"
      (fntyp (InstalledInput IterVirtual) Outcome).
End GetIterHdr.
