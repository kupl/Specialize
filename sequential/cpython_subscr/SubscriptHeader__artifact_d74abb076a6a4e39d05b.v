From CRIS.common Require Import CRIS.
From CRIS.cpython_subscr Require Import Subscript SubscriptGetitem.
From CRIS.cpython_subscr.generated Require Import
  SubscriptGetitemConstructionExtracted__artifact_d74abb076a6a4e39d05b.

Module SubscriptHdr.
  Import CPythonSubscript.

  Definition list_int :=
    fnsig "CPython.BINARY_OP_SUBSCR_LIST_INT.dispatch" (fntyp State Outcome).
  Definition tuple_int :=
    fnsig "CPython.BINARY_OP_SUBSCR_TUPLE_INT.dispatch" (fntyp State Outcome).
  Definition str_int :=
    fnsig "CPython.BINARY_OP_SUBSCR_STR_INT.dispatch" (fntyp State Outcome).
  Definition ustr_int :=
    fnsig "CPython.BINARY_OP_SUBSCR_USTR_INT.dispatch" (fntyp State Outcome).
  Definition dict :=
    fnsig "CPython.BINARY_OP_SUBSCR_DICT.dispatch" (fntyp State Outcome).
  Definition list_slice :=
    fnsig "CPython.BINARY_OP_SUBSCR_LIST_SLICE.dispatch" (fntyp State Outcome).
  Definition getitem :=
    fnsig "CPython.BINARY_OP_SUBSCR_GETITEM.dispatch"
      (fntyp SubscriptGetitemConstructionExtracted__artifact_d74abb076a6a4e39d05b.InstalledInput
        CPythonSubscriptGetitem.Outcome).
End SubscriptHdr.
