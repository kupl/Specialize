From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import StoreAttr StoreAttrHeader__artifact_9291cfd8139e94db25dd.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted__artifact_9291cfd8139e94db25dd.

Module StoreAttrGeneric__artifact_9291cfd8139e94db25dd. Section StoreAttrGeneric__artifact_9291cfd8139e94db25dd.
  Import CPythonStoreAttr StoreAttrConstructionExtracted__artifact_9291cfd8139e94db25dd.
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
End StoreAttrGeneric__artifact_9291cfd8139e94db25dd. End StoreAttrGeneric__artifact_9291cfd8139e94db25dd.
