(** Generated from CPython's path-sensitive
    [specialize_class_load_attr] cache construction and bytecode execution IR.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrClassConstructionExtracted.
  Import CPythonLoadAttrClass.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition construction_source : string :=
    "Python/specialize.c".
  Definition construction_function : string := "specialize_class_load_attr".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.
  Definition cache_field_names : list string :=
    ["counter"; "type_version"; "keys_version"; "dict_offset"; "descr"].
  Definition cache_offsets : list nat := [0; 1; 3; 3; 5].

  Definition class_metaclass_check : bool :=
    false.
  Definition class_install_line : nat := 1239.
  Definition class_branch_conditions : list string :=
    ["metaclass_check"].
  Definition class_branch_directions : list bool :=
    [false].
  Definition class_cache_offsets : list nat :=
    [1; 5].
  Definition class_layout_fields : list string :=
    ["type_version"; "descr"].
  Definition class_written_values : list string :=
    ["tp_version"; "descr"].
  Definition class_execution_uops : list string :=
    ["_CHECK_ATTR_CLASS"; "_LOAD_ATTR_CLASS"].
  Definition class_execution_guards : list string :=
    ["! PyType_Check ( owner_o )"; "FT_ATOMIC_LOAD_UINT_RELAXED ( ( ( PyTypeObject * ) owner_o ) -> tp_version_tag ) != type_version"].
  Definition class_source_protocol : string :=
    "immutable-class-version@type-version".

  Definition class_with_metaclass_check_metaclass_check : bool :=
    true.
  Definition class_with_metaclass_check_install_line : nat := 1235.
  Definition class_with_metaclass_check_branch_conditions : list string :=
    ["metaclass_check"].
  Definition class_with_metaclass_check_branch_directions : list bool :=
    [true].
  Definition class_with_metaclass_check_cache_offsets : list nat :=
    [1; 3; 5].
  Definition class_with_metaclass_check_layout_fields : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition class_with_metaclass_check_written_values : list string :=
    ["meta_version"; "tp_version"; "descr"].
  Definition class_with_metaclass_check_execution_uops : list string :=
    ["_GUARD_TYPE_VERSION"; "_CHECK_ATTR_CLASS"; "_LOAD_ATTR_CLASS"].
  Definition class_with_metaclass_check_execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "! PyType_Check ( owner_o )"; "FT_ATOMIC_LOAD_UINT_RELAXED ( ( ( PyTypeObject * ) owner_o ) -> tp_version_tag ) != type_version"].
  Definition class_with_metaclass_check_source_protocol : string :=
    "metaclass@type-version+class@keys-version".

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
End LoadAttrClassConstructionExtracted.

Print Assumptions LoadAttrClassConstructionExtracted.installed_cache_sound.
