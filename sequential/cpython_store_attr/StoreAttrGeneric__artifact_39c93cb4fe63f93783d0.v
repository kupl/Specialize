From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import StoreAttr StoreAttrHeader__artifact_39c93cb4fe63f93783d0.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted__artifact_39c93cb4fe63f93783d0.

Module StoreAttrGeneric__artifact_39c93cb4fe63f93783d0. Section StoreAttrGeneric__artifact_39c93cb4fe63f93783d0.
  Import CPythonStoreAttr StoreAttrConstructionExtracted__artifact_39c93cb4fe63f93783d0.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (input : InstalledInput) : itree crisE Outcome :=
    Ret (generic_store_attr (installed_state input)).

  Definition run_instance_value (input : InstanceValueInstalledInput)
      : itree crisE Outcome :=
    Ret (generic_store_attr (instance_value_installed_state input)).

  Definition run_with_hint (input : WithHintInstalledInput)
      : itree crisE Outcome :=
    Ret (generic_store_attr (with_hint_installed_state input)).

  Definition fnsems : fnsemmap :=
    {[fid StoreAttrHdr.run #
        (msk_scp scopes msk_true, (None, cfunU StoreAttrHdr.run run));
      fid StoreAttrHdr.instance_value #
        (msk_scp scopes msk_true,
          (None, cfunU StoreAttrHdr.instance_value run_instance_value));
      fid StoreAttrHdr.with_hint #
        (msk_scp scopes msk_true,
          (None, cfunU StoreAttrHdr.with_hint run_with_hint))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End StoreAttrGeneric__artifact_39c93cb4fe63f93783d0. End StoreAttrGeneric__artifact_39c93cb4fe63f93783d0.
