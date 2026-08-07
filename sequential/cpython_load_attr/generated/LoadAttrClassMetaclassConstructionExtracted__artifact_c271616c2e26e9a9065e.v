(** Generated from one source-isolated
    [specialize_class_load_attr] route in 3.14.6+
    (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrClassMetaclassConstructionExtracted__artifact_c271616c2e26e9a9065e.
  Import CPythonLoadAttrClass.

  Definition source_version : string := "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition construction_source : string :=
    "Python/specialize.c".
  Definition construction_function : string := "specialize_class_load_attr".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.
  Definition cache_field_names : list string :=
    ["counter"; "type_version"; "keys_version"; "dict_offset"; "descr"].
  Definition cache_offsets : list nat := [0; 1; 3; 3; 5].

  Definition class_with_metaclass_check_metaclass_check : bool :=
    true.
  Definition class_with_metaclass_check_install_line : nat := 1571.
  Definition class_with_metaclass_check_branch_conditions : list string :=
    ["metaclass_check"].
  Definition class_with_metaclass_check_branch_directions : list bool :=
    [true].
  Definition class_with_metaclass_check_cache_offsets : list nat :=
    [1; 3; 5].
  Definition class_with_metaclass_check_layout_fields : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition class_with_metaclass_check_written_values : list string :=
    ["tp_version"; "meta_version"; "descr"].
  Definition class_with_metaclass_check_execution_uops : list string :=
    ["_CHECK_ATTR_CLASS"; "_GUARD_TYPE_VERSION"; "_LOAD_ATTR_CLASS"].
  Definition class_with_metaclass_check_execution_guards : list string :=
    ["! PyType_Check ( owner_o )"; "FT_ATOMIC_LOAD_UINT_RELAXED ( ( ( PyTypeObject * ) owner_o ) -> tp_version_tag ) != type_version"; "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"].
  Definition class_with_metaclass_check_source_protocol : string :=
    "class@type-version+metaclass@keys-version".

  Record InstalledInput (kind : specialization_kind) : Type := {
    installed_class_version : nat;
    installed_meta_version : nat;
    installed_descriptor : nat;
    installed_state : State;
    installed_class_version_nonzero : installed_class_version <> 0;
    installed_meta_version_required :
      kind = ClassWithMetaclassCheck -> installed_meta_version <> 0;
    installed_hybrid_contract :
      cache_sound
        {| cache_kind := kind;
           expected_class_version := installed_class_version;
           expected_meta_version := installed_meta_version;
           cached_descriptor := installed_descriptor |}
        installed_state;
  }.

  Arguments installed_class_version {kind} _.
  Arguments installed_meta_version {kind} _.
  Arguments installed_descriptor {kind} _.
  Arguments installed_state {kind} _.
  Arguments installed_hybrid_contract {kind} _.

  Definition installed_cache {kind} (input : InstalledInput kind) : Cache :=
    {| cache_kind := kind;
       expected_class_version := installed_class_version input;
       expected_meta_version := installed_meta_version input;
       cached_descriptor := installed_descriptor input |}.

  Theorem installed_cache_sound :
    forall kind (input : InstalledInput kind),
      cache_sound (installed_cache input) (installed_state input).
  Proof. intros kind input. exact (installed_hybrid_contract input). Qed.

  Definition remaining_trusted_contracts : list string :=
    ["metaclass-descriptor-classification+recursive-version-invalidation"; "class-descriptor-classification+recursive-version-invalidation"; "borrowed-class-descriptor-lifetime-under-mro-invalidation"].
End LoadAttrClassMetaclassConstructionExtracted__artifact_c271616c2e26e9a9065e.

Print Assumptions LoadAttrClassMetaclassConstructionExtracted__artifact_c271616c2e26e9a9065e.installed_cache_sound.
