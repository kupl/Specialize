From CRIS.common Require Import CRIS.
From CRIS.cpython_for_iter Require Import ForIter.
From CRIS.cpython_for_iter.generated Require Import
  ForIterConstructionExtracted__artifact_4c2cfa0f09f5f6e1a05d.

Module ForIterHdr.
  Import CPythonForIter ForIterConstructionExtracted__artifact_4c2cfa0f09f5f6e1a05d.

  Definition list :=
    fnsig "CPython.FOR_ITER_LIST.dispatch"
      (fntyp (InstalledInput IterList) Outcome).
  Definition tuple :=
    fnsig "CPython.FOR_ITER_TUPLE.dispatch"
      (fntyp (InstalledInput IterTuple) Outcome).
  Definition range :=
    fnsig "CPython.FOR_ITER_RANGE.dispatch"
      (fntyp (InstalledInput IterRange) Outcome).
  Definition gen :=
    fnsig "CPython.FOR_ITER_GEN.dispatch"
      (fntyp (InstalledInput IterGen) Outcome).
  Definition virtual :=
    fnsig "CPython.FOR_ITER_VIRTUAL.dispatch"
      (fntyp (InstalledInput IterVirtual) Outcome).
End ForIterHdr.
