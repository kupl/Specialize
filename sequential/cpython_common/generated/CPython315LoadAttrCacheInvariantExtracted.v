From Stdlib Require Import String.
From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue LoadAttrCacheInvariant LoadAttrSlot.
From CRIS.cpython_common Require Import LoadAttrCacheInvariant.
Import LoadAttrCacheInvariant.
Open Scope string_scope.
Definition source_binding_sha256 : string := "dfd60e4775cea60c298eeff7d244e298824c7fe9fec48a623ce3fc8432f73e2e".

Definition load_attr_class_input : InstallerInput :=
  {| captured_classification := CClass;
     sampled_version := 1; resolved_location := 0;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_class_minimal_invariant :
  MinimalInvariant load_attr_class_input (install load_attr_class_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_class_with_metaclass_check_input : InstallerInput :=
  {| captured_classification := CClass;
     sampled_version := 2; resolved_location := 1;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_class_with_metaclass_check_minimal_invariant :
  MinimalInvariant load_attr_class_with_metaclass_check_input (install load_attr_class_with_metaclass_check_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_getattribute_overridden_input : InstallerInput :=
  {| captured_classification := CGetattribute;
     sampled_version := 3; resolved_location := 2;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_getattribute_overridden_minimal_invariant :
  MinimalInvariant load_attr_getattribute_overridden_input (install load_attr_getattribute_overridden_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_instance_value_input : InstallerInput :=
  {| captured_classification := CAbsent;
     sampled_version := 4; resolved_location := 3;
     location_origin := FromNameLookup;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_instance_value_minimal_invariant :
  MinimalInvariant load_attr_instance_value_input (install load_attr_instance_value_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_method_lazy_dict_input : InstallerInput :=
  {| captured_classification := CMethod;
     sampled_version := 5; resolved_location := 4;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_method_lazy_dict_minimal_invariant :
  MinimalInvariant load_attr_method_lazy_dict_input (install load_attr_method_lazy_dict_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_method_no_dict_input : InstallerInput :=
  {| captured_classification := CMethod;
     sampled_version := 6; resolved_location := 5;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_method_no_dict_minimal_invariant :
  MinimalInvariant load_attr_method_no_dict_input (install load_attr_method_no_dict_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_method_with_values_input : InstallerInput :=
  {| captured_classification := CMethod;
     sampled_version := 7; resolved_location := 6;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_method_with_values_minimal_invariant :
  MinimalInvariant load_attr_method_with_values_input (install load_attr_method_with_values_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_module_input : InstallerInput :=
  {| captured_classification := CAbsent;
     sampled_version := 8; resolved_location := 7;
     location_origin := FromModuleDict;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_module_minimal_invariant :
  MinimalInvariant load_attr_module_input (install load_attr_module_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_nondescriptor_no_dict_input : InstallerInput :=
  {| captured_classification := CNonDescriptor;
     sampled_version := 9; resolved_location := 8;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_nondescriptor_no_dict_minimal_invariant :
  MinimalInvariant load_attr_nondescriptor_no_dict_input (install load_attr_nondescriptor_no_dict_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_nondescriptor_with_values_input : InstallerInput :=
  {| captured_classification := CNonDescriptor;
     sampled_version := 10; resolved_location := 9;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_nondescriptor_with_values_minimal_invariant :
  MinimalInvariant load_attr_nondescriptor_with_values_input (install load_attr_nondescriptor_with_values_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_property_input : InstallerInput :=
  {| captured_classification := CProperty;
     sampled_version := 11; resolved_location := 10;
     location_origin := FromDescriptor;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_property_minimal_invariant :
  MinimalInvariant load_attr_property_input (install load_attr_property_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_slot_input : InstallerInput :=
  {| captured_classification := CObjectSlot;
     sampled_version := 12; resolved_location := 11;
     location_origin := FromSlotOffset;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_slot_minimal_invariant :
  MinimalInvariant load_attr_slot_input (install load_attr_slot_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Definition load_attr_with_hint_input : InstallerInput :=
  {| captured_classification := CAbsent;
     sampled_version := 13; resolved_location := 12;
     location_origin := FromNameLookup;
     classification_source_checked := true;
     classification_source_evidence := eq_refl;
     layout_source_checked := true;
     layout_source_evidence := eq_refl |}.
Theorem load_attr_with_hint_minimal_invariant :
  MinimalInvariant load_attr_with_hint_input (install load_attr_with_hint_input).
Proof. apply installer_establishes_minimal_invariant. Qed.

Theorem instance_value_source_installed_cache_sound :
  forall input : CPythonLoadAttrCache.CertifiedInput,
    CPythonLoadAttr.cache_sound
      (CPythonLoadAttrCache.input_cache input)
      (CPythonLoadAttrCache.input_state input).
Proof. apply CPythonLoadAttrCache.input_cache_sound. Qed.
Print Assumptions instance_value_source_installed_cache_sound.

Theorem slot_source_installed_cache_sound :
  forall input : CPythonLoadAttrSlot.SlotCertifiedInput,
    CPythonLoadAttrSlot.cache_sound
      (CPythonLoadAttrSlot.slot_input_cache input)
      (CPythonLoadAttrSlot.slot_input_state input).
Proof. apply CPythonLoadAttrSlot.slot_input_cache_sound. Qed.
Print Assumptions slot_source_installed_cache_sound.

Theorem relation_preserved_certificate : mutation_safe RelationPreserved.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions relation_preserved_certificate.

Theorem value_only_relation_preserved_certificate : mutation_safe ValueOnlyRelationPreserved.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions value_only_relation_preserved_certificate.

Theorem shared_keys_append_relation_preserved_certificate : mutation_safe SharedKeysAppendRelationPreserved.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions shared_keys_append_relation_preserved_certificate.

Theorem exact_name_relation_revalidated_certificate : mutation_safe ExactNameRelationRevalidated.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions exact_name_relation_revalidated_certificate.

Theorem cached_slot_invalidated_certificate : mutation_safe CachedSlotInvalidated.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions cached_slot_invalidated_certificate.

Theorem type_mutation_certificate : mutation_safe TypeVersionCleared.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions type_mutation_certificate.

Theorem subclass_mutation_certificate : mutation_safe RecursiveSubclassVersionCleared.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions subclass_mutation_certificate.

Theorem keys_version_invalidated_certificate : mutation_safe KeysVersionCleared.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions keys_version_invalidated_certificate.

Theorem inline_layout_invalidated_certificate : mutation_safe InlineLayoutInvalidated.
Proof. apply covered_mutation_preserves_or_invalidates. Qed.
Print Assumptions inline_layout_invalidated_certificate.
