From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import StoreAttr StoreAttrHeader__artifact_8e183af4b17b1c48ba72.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted__artifact_8e183af4b17b1c48ba72 StoreAttrInstanceValueExtracted__artifact_8e183af4b17b1c48ba72
  StoreAttrSlotExtracted__artifact_8e183af4b17b1c48ba72 StoreAttrWithHintExtracted__artifact_8e183af4b17b1c48ba72.

Module StoreAttrSpecialized__artifact_8e183af4b17b1c48ba72. Section StoreAttrSpecialized__artifact_8e183af4b17b1c48ba72.
  Import CPythonStoreAttr StoreAttrConstructionExtracted__artifact_8e183af4b17b1c48ba72.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (input : InstalledInput) : itree crisE Outcome :=
    Ret (StoreAttrSlotExtracted__artifact_8e183af4b17b1c48ba72.extracted_dispatch input).

  Definition run_instance_value (input : InstanceValueInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrInstanceValueExtracted__artifact_8e183af4b17b1c48ba72.extracted_dispatch input).

  Definition run_with_hint (input : WithHintInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrWithHintExtracted__artifact_8e183af4b17b1c48ba72.extracted_dispatch input).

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
End StoreAttrSpecialized__artifact_8e183af4b17b1c48ba72. End StoreAttrSpecialized__artifact_8e183af4b17b1c48ba72.
