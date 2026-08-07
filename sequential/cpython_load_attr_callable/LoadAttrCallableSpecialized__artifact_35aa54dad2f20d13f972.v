From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr_callable Require Import
  LoadAttrCallable LoadAttrCallableHeader.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrPropertyExtracted LoadAttrGetAttributeOverriddenExtracted__artifact_35aa54dad2f20d13f972.

Module LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972. Section LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.
  Import CPythonLoadAttrCallable.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_property (arg : CertifiedInput KProperty)
      : itree crisE Outcome :=
    Ret (LoadAttrPropertyExtracted.extracted_dispatch
      (input_cache arg) (input_state KProperty arg)).

  Definition run_getattribute (arg : CertifiedInput KGetAttribute)
      : itree crisE Outcome :=
    Ret (LoadAttrGetAttributeOverriddenExtracted__artifact_35aa54dad2f20d13f972.extracted_dispatch
      (input_cache arg) (input_state KGetAttribute arg)).

  Lemma run_property_result_matches_generic
      (arg : CertifiedInput KProperty) :
    LoadAttrPropertyExtracted.extracted_dispatch
      (input_cache arg) (input_state KProperty arg) =
    generic_load_attr (input_state KProperty arg).
  Proof.
    unfold input_cache.
    apply LoadAttrPropertyExtracted.extracted_dispatch_matches_generic.
    exact (input_invalidation KProperty arg).
  Qed.

  Lemma run_getattribute_result_matches_generic
      (arg : CertifiedInput KGetAttribute) :
    LoadAttrGetAttributeOverriddenExtracted__artifact_35aa54dad2f20d13f972.extracted_dispatch
      (input_cache arg) (input_state KGetAttribute arg) =
    generic_load_attr (input_state KGetAttribute arg).
  Proof.
    unfold input_cache.
    apply LoadAttrGetAttributeOverriddenExtracted__artifact_35aa54dad2f20d13f972.extracted_dispatch_matches_generic.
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
End LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972. End LoadAttrCallableSpecialized__artifact_35aa54dad2f20d13f972.
