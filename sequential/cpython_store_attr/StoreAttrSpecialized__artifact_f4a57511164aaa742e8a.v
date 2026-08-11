From CRIS.common Require Import CRIS.
From CRIS.cpython_store_attr Require Import StoreAttr StoreAttrHeader__artifact_f4a57511164aaa742e8a.
From CRIS.cpython_store_attr.generated Require Import
  StoreAttrConstructionExtracted__artifact_f4a57511164aaa742e8a StoreAttrInstanceValueExtracted__artifact_f4a57511164aaa742e8a
  StoreAttrSlotExtracted__artifact_f4a57511164aaa742e8a StoreAttrWithHintExtracted__artifact_f4a57511164aaa742e8a.

Module StoreAttrSpecialized__artifact_f4a57511164aaa742e8a. Section StoreAttrSpecialized__artifact_f4a57511164aaa742e8a.
  Import CPythonStoreAttr StoreAttrConstructionExtracted__artifact_f4a57511164aaa742e8a.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (input : InstalledInput) : itree crisE Outcome :=
    Ret (StoreAttrSlotExtracted__artifact_f4a57511164aaa742e8a.extracted_dispatch input).

  Definition run_instance_value (input : InstanceValueInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrInstanceValueExtracted__artifact_f4a57511164aaa742e8a.extracted_dispatch input).

  Definition run_with_hint (input : WithHintInstalledInput)
      : itree crisE Outcome :=
    Ret (StoreAttrWithHintExtracted__artifact_f4a57511164aaa742e8a.extracted_dispatch input).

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
End StoreAttrSpecialized__artifact_f4a57511164aaa742e8a. End StoreAttrSpecialized__artifact_f4a57511164aaa742e8a.
