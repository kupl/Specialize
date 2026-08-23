From CRIS.common Require Import CRIS.
From CRIS.cpython_store_subscr Require Import StoreSubscr.
From CRIS.cpython_store_subscr.generated Require Import
  StoreSubscrConstructionExtracted__artifact_7037afbe494b16788d64.

Module StoreSubscrHdr.
  Import CPythonStoreSubscr StoreSubscrConstructionExtracted__artifact_7037afbe494b16788d64.

  Definition list_int :=
    fnsig "CPython.STORE_SUBSCR_LIST_INT.dispatch"
      (fntyp (InstalledInput StoreListInt) Outcome).
  Definition dict :=
    fnsig "CPython.STORE_SUBSCR_DICT.dispatch"
      (fntyp (InstalledInput StoreDict) Outcome).
End StoreSubscrHdr.
