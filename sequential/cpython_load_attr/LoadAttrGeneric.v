From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant LoadAttrSlot LoadAttrWithHint
  LoadAttrModule LoadAttrMethod LoadAttrClass LoadAttrHeader.
From CRIS.cpython_load_attr.generated Require Import
  LoadAttrVersionedPropertyConstructionExtracted
  LoadAttrMethodConstructionExtracted LoadAttrClassConstructionExtracted.

Module LoadAttrGeneric. Section LoadAttrGeneric.
  Import CPythonLoadAttr CPythonLoadAttrCache.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run (arg : CertifiedInput) : itree crisE Outcome :=
    Ret (generic_load_attr (input_state arg)).

  Definition run_slot
      (arg : LoadAttrVersionedPropertyConstructionExtracted.InstalledInput)
      : itree crisE CPythonLoadAttrSlot.Outcome :=
    Ret (CPythonLoadAttrSlot.generic_load_attr
      (LoadAttrVersionedPropertyConstructionExtracted.installed_state arg)).

  Definition run_with_hint
      (arg : LoadAttrVersionedPropertyConstructionExtracted.HintInstalledInput)
      : itree crisE CPythonLoadAttrWithHint.Outcome :=
    Ret (CPythonLoadAttrWithHint.generic_load_attr
      (LoadAttrVersionedPropertyConstructionExtracted.hint_installed_state arg)).

  Definition run_module
      (arg : LoadAttrVersionedPropertyConstructionExtracted.ModuleInstalledInput)
      : itree crisE CPythonLoadAttrModule.Outcome :=
    Ret (CPythonLoadAttrModule.generic_load_attr
      (LoadAttrVersionedPropertyConstructionExtracted.module_installed_state arg)).

  Definition run_method {kind}
      (arg : LoadAttrMethodConstructionExtracted.InstalledInput kind)
      : itree crisE CPythonLoadAttrMethod.Outcome :=
    Ret (CPythonLoadAttrMethod.generic_load_attr kind
      (LoadAttrMethodConstructionExtracted.installed_state arg)).

  Definition run_class {kind}
      (arg : LoadAttrClassConstructionExtracted.InstalledInput kind)
      : itree crisE CPythonLoadAttrClass.Outcome :=
    Ret (CPythonLoadAttrClass.generic_load_attr
      (LoadAttrClassConstructionExtracted.installed_state arg)).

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
          (None, cfunU LoadAttrHdr.method_with_values run_method));
      fid LoadAttrHdr.method_no_dict #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.method_no_dict run_method));
      fid LoadAttrHdr.method_lazy_dict #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.method_lazy_dict run_method));
      fid LoadAttrHdr.nondescriptor_with_values #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.nondescriptor_with_values run_method));
      fid LoadAttrHdr.nondescriptor_no_dict #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.nondescriptor_no_dict run_method));
      fid LoadAttrHdr.class_attr #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.class_attr run_class));
      fid LoadAttrHdr.class_with_metaclass_check #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrHdr.class_with_metaclass_check run_class))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadAttrGeneric. End LoadAttrGeneric.
