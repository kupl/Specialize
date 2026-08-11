From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import StoreAttr.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted__artifact_df1798b68f27d2119c99.

Module StoreAttrHdr.
  Import CPythonStoreAttr StoreAttrConstructionExtracted__artifact_df1798b68f27d2119c99.

  (** Source-certified dispatch steps for the three STORE_ATTR backends whose
      cache construction and runtime guards are currently joined end to end. *)
  Definition run :=
    fnsig "CPython.STORE_ATTR_SLOT.dispatch" (fntyp InstalledInput Outcome).

  Definition instance_value :=
    fnsig "CPython.STORE_ATTR_INSTANCE_VALUE.dispatch"
      (fntyp InstanceValueInstalledInput Outcome).

  Definition with_hint :=
    fnsig "CPython.STORE_ATTR_WITH_HINT.dispatch"
      (fntyp WithHintInstalledInput Outcome).
End StoreAttrHdr.
