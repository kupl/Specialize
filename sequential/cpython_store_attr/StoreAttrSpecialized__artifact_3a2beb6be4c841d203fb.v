From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import StoreAttr StoreAttrHeader__artifact_3a2beb6be4c841d203fb.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted__artifact_3a2beb6be4c841d203fb StoreAttrInstanceValueExtracted__artifact_3a2beb6be4c841d203fb
  StoreAttrSlotExtracted__artifact_3a2beb6be4c841d203fb StoreAttrWithHintExtracted__artifact_3a2beb6be4c841d203fb.

Module StoreAttrSpecialized__artifact_3a2beb6be4c841d203fb. Section StoreAttrSpecialized__artifact_3a2beb6be4c841d203fb.
  Import CPythonStoreAttr StoreAttrConstructionExtracted__artifact_3a2beb6be4c841d203fb.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (input : InstalledInput) : itree crisE Outcome :=
    Ret (StoreAttrSlotExtracted__artifact_3a2beb6be4c841d203fb.extracted_dispatch input).

  Definition run_instance_value (input : InstanceValueInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrInstanceValueExtracted__artifact_3a2beb6be4c841d203fb.extracted_dispatch input).

  Definition run_with_hint (input : WithHintInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrWithHintExtracted__artifact_3a2beb6be4c841d203fb.extracted_dispatch input).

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
End StoreAttrSpecialized__artifact_3a2beb6be4c841d203fb. End StoreAttrSpecialized__artifact_3a2beb6be4c841d203fb.
