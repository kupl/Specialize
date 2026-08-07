From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import StoreAttr StoreAttrHeader.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted StoreAttrInstanceValueExtracted
  StoreAttrSlotExtracted StoreAttrWithHintExtracted__artifact_ad4111fb8270e82bdb41.

Module StoreAttrSpecialized__artifact_ad4111fb8270e82bdb41. Section StoreAttrSpecialized__artifact_ad4111fb8270e82bdb41.
  Import CPythonStoreAttr StoreAttrConstructionExtracted.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (input : InstalledInput) : itree crisE Outcome :=
    Ret (StoreAttrSlotExtracted.extracted_dispatch input).

  Definition run_instance_value (input : InstanceValueInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrInstanceValueExtracted.extracted_dispatch input).

  Definition run_with_hint (input : WithHintInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrWithHintExtracted__artifact_ad4111fb8270e82bdb41.extracted_dispatch input).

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
End StoreAttrSpecialized__artifact_ad4111fb8270e82bdb41. End StoreAttrSpecialized__artifact_ad4111fb8270e82bdb41.
