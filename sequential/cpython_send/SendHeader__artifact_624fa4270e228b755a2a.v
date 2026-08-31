From CRIS.common Require Import CRIS.
From CRIS.cpython_send Require Import Send.
From CRIS.cpython_send.generated Require Import SendConstructionExtracted__artifact_624fa4270e228b755a2a.

Module SendHdr.
  Import CPythonSend SendConstructionExtracted__artifact_624fa4270e228b755a2a.

  Definition gen :=
    fnsig "CPython.SEND_GEN.dispatch"
      (fntyp (InstalledInput SendGen) Outcome).
  Definition virtual :=
    fnsig "CPython.SEND_VIRTUAL.dispatch"
      (fntyp (InstalledInput SendVirtual) Outcome).
  Definition async_gen :=
    fnsig "CPython.SEND_ASYNC_GEN.dispatch"
      (fntyp (InstalledInput SendAsyncGen) Outcome).
End SendHdr.
