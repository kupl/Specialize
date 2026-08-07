From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant LoadAttrSlot LoadAttrWithHint
  LoadAttrModule LoadAttrMethod LoadAttrClass LoadAttrHeader.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrInstanceValueExtracted
  LoadAttrVersionedPropertyConstructionExtracted LoadAttrSlotExtracted
  LoadAttrWithHintExtracted LoadAttrModuleExtracted
  LoadAttrMethodConstructionExtracted
  LoadAttrMethodWithValuesExtracted LoadAttrMethodNoDictExtracted__artifact_26e1ed82cc0f1243975a
  LoadAttrMethodLazyDictExtracted LoadAttrNondescriptorWithValuesExtracted
  LoadAttrNondescriptorNoDictExtracted LoadAttrClassConstructionExtracted
  LoadAttrClassExtracted LoadAttrClassWithMetaclassCheckExtracted.
From CRIS.cpython_common Require Import Specialization.

Module LoadAttrSpecialized__artifact_26e1ed82cc0f1243975a. Section LoadAttrSpecialized__artifact_26e1ed82cc0f1243975a.
  Import CPythonLoadAttr CPythonLoadAttrCache LoadAttrInstanceValueExtracted.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (arg : CertifiedInput) : itree crisE Outcome :=
    Ret (CPythonSpecialization.dispatch
      (extracted_semantics (input_cache arg)) (input_state arg)).

  Definition run_slot
      (arg : LoadAttrVersionedPropertyConstructionExtracted.InstalledInput)
      : itree crisE CPythonLoadAttrSlot.Outcome :=
    Ret (LoadAttrSlotExtracted.extracted_dispatch arg).

  Definition run_with_hint
      (arg : LoadAttrVersionedPropertyConstructionExtracted.HintInstalledInput)
      : itree crisE CPythonLoadAttrWithHint.Outcome :=
    Ret (LoadAttrWithHintExtracted.extracted_dispatch arg).

  Definition run_module
      (arg : LoadAttrVersionedPropertyConstructionExtracted.ModuleInstalledInput)
      : itree crisE CPythonLoadAttrModule.Outcome :=
    Ret (LoadAttrModuleExtracted.extracted_dispatch arg).

  Definition run_method_with_values
      (arg : LoadAttrMethodWithValuesExtracted.Input)
      : itree crisE CPythonLoadAttrMethod.Outcome :=
    Ret (LoadAttrMethodWithValuesExtracted.extracted_dispatch arg).

  Definition run_method_no_dict
      (arg : LoadAttrMethodNoDictExtracted__artifact_26e1ed82cc0f1243975a.Input)
      : itree crisE CPythonLoadAttrMethod.Outcome :=
    Ret (LoadAttrMethodNoDictExtracted__artifact_26e1ed82cc0f1243975a.extracted_dispatch arg).

  Definition run_method_lazy_dict
      (arg : LoadAttrMethodLazyDictExtracted.Input)
      : itree crisE CPythonLoadAttrMethod.Outcome :=
    Ret (LoadAttrMethodLazyDictExtracted.extracted_dispatch arg).

  Definition run_nondescriptor_with_values
      (arg : LoadAttrNondescriptorWithValuesExtracted.Input)
      : itree crisE CPythonLoadAttrMethod.Outcome :=
    Ret (LoadAttrNondescriptorWithValuesExtracted.extracted_dispatch arg).

  Definition run_nondescriptor_no_dict
      (arg : LoadAttrNondescriptorNoDictExtracted.Input)
      : itree crisE CPythonLoadAttrMethod.Outcome :=
    Ret (LoadAttrNondescriptorNoDictExtracted.extracted_dispatch arg).

  Definition run_class
      (arg : LoadAttrClassExtracted.Input)
      : itree crisE CPythonLoadAttrClass.Outcome :=
    Ret (LoadAttrClassExtracted.extracted_dispatch arg).

  Definition run_class_with_metaclass_check
      (arg : LoadAttrClassWithMetaclassCheckExtracted.Input)
      : itree crisE CPythonLoadAttrClass.Outcome :=
    Ret (LoadAttrClassWithMetaclassCheckExtracted.extracted_dispatch arg).

  Lemma run_result_matches_generic (arg : CertifiedInput) :
    CPythonSpecialization.dispatch
      (extracted_semantics (input_cache arg)) (input_state arg) =
    generic_load_attr (input_state arg).
  Proof.
    unfold input_cache.
    apply extracted_installed_cache_dispatch_matches_generic.
    exact (input_type_version_layout arg).
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid LoadAttrHdr.run #
        (msk_scp scopes msk_true, (None, cfunU LoadAttrHdr.run run));
      fid LoadAttrHdr.slot #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.slot run_slot));
      fid LoadAttrHdr.with_hint #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.with_hint run_with_hint));
      fid LoadAttrHdr.module_attr #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.module_attr run_module));
      fid LoadAttrHdr.method_with_values #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.method_with_values run_method_with_values));
      fid LoadAttrHdr.method_no_dict #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.method_no_dict run_method_no_dict));
      fid LoadAttrHdr.method_lazy_dict #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.method_lazy_dict run_method_lazy_dict));
      fid LoadAttrHdr.nondescriptor_with_values #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.nondescriptor_with_values
            run_nondescriptor_with_values));
      fid LoadAttrHdr.nondescriptor_no_dict #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.nondescriptor_no_dict
            run_nondescriptor_no_dict));
      fid LoadAttrHdr.class_attr #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.class_attr run_class));
      fid LoadAttrHdr.class_with_metaclass_check #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.class_with_metaclass_check
            run_class_with_metaclass_check))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadAttrSpecialized__artifact_26e1ed82cc0f1243975a. End LoadAttrSpecialized__artifact_26e1ed82cc0f1243975a.
