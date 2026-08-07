From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr_callable Require Import
  LoadAttrCallable LoadAttrCallableHeader.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrPropertyExtracted__artifact_7855b846af9dde159e9e LoadAttrGetAttributeOverriddenExtracted.

Module LoadAttrCallableSpecialized__artifact_7855b846af9dde159e9e. Section LoadAttrCallableSpecialized__artifact_7855b846af9dde159e9e.
  Import CPythonLoadAttrCallable.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_property (arg : CertifiedInput KProperty)
      : itree crisE Outcome :=
    Ret (LoadAttrPropertyExtracted__artifact_7855b846af9dde159e9e.extracted_dispatch
      (input_cache arg) (input_state KProperty arg)).

  Definition run_getattribute (arg : CertifiedInput KGetAttribute)
      : itree crisE Outcome :=
    Ret (LoadAttrGetAttributeOverriddenExtracted.extracted_dispatch
      (input_cache arg) (input_state KGetAttribute arg)).

  Lemma run_property_result_matches_generic
      (arg : CertifiedInput KProperty) :
    LoadAttrPropertyExtracted__artifact_7855b846af9dde159e9e.extracted_dispatch
      (input_cache arg) (input_state KProperty arg) =
    generic_load_attr (input_state KProperty arg).
  Proof.
    unfold input_cache.
    apply LoadAttrPropertyExtracted__artifact_7855b846af9dde159e9e.extracted_dispatch_matches_generic.
    exact (input_invalidation KProperty arg).
  Qed.

  Lemma run_getattribute_result_matches_generic
      (arg : CertifiedInput KGetAttribute) :
    LoadAttrGetAttributeOverriddenExtracted.extracted_dispatch
      (input_cache arg) (input_state KGetAttribute arg) =
    generic_load_attr (input_state KGetAttribute arg).
  Proof.
    unfold input_cache.
    apply LoadAttrGetAttributeOverriddenExtracted.extracted_dispatch_matches_generic.
    exact (input_invalidation KGetAttribute arg).
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid LoadAttrCallableHdr.property #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrCallableHdr.property run_property));
      fid LoadAttrCallableHdr.getattribute #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrCallableHdr.getattribute run_getattribute))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadAttrCallableSpecialized__artifact_7855b846af9dde159e9e. End LoadAttrCallableSpecialized__artifact_7855b846af9dde159e9e.
