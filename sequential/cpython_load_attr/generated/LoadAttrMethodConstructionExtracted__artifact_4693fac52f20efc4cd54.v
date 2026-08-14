(** Generated from CPython's path-sensitive
    [specialize_attr_loadclassattr] cache construction and bytecode execution
    IR. 3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrMethod.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrMethodConstructionExtracted__artifact_4693fac52f20efc4cd54.
  Import CPythonLoadAttrMethod.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition construction_source : string :=
    "Python/specialize.c".
  Definition layout_source : string := "Include/internal/pycore_code.h".
  Definition construction_function : string := "specialize_attr_loadclassattr".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.
  Definition cache_field_names : list string :=
    ["counter"; "type_version"; "keys_version"; "dict_offset"; "descr"].
  Definition cache_offsets : list nat := [0; 1; 3; 3; 5].
  Definition cache_sizes : list nat := [1; 2; 2; 1; 4].

  Definition method_with_values_profile : string := "WITH_VALUES".
  Definition method_with_values_is_method : bool :=
    true.
  Definition method_with_values_install_line : nat := 1290.
  Definition method_with_values_target_expression : string :=
    "is_method ? LOAD_ATTR_METHOD_WITH_VALUES : LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES".
  Definition method_with_values_branch_conditions : list string :=
    ["tp_flags & Py_TPFLAGS_INLINE_VALUES"; "is_method"].
  Definition method_with_values_branch_directions : list bool :=
    [true; true].
  Definition method_with_values_cache_offsets : list nat :=
    [1; 3; 5].
  Definition method_with_values_cache_sizes : list nat :=
    [2; 2; 4].
  Definition method_with_values_layout_fields : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition method_with_values_written_values : list string :=
    ["tp_version"; "shared_keys_version"; "descr"].
  Definition method_with_values_execution_names : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition method_with_values_execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "! FT_ATOMIC_LOAD_UINT8 ( ivs -> valid )"; "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != keys_version"].

  Definition nondescriptor_with_values_profile : string := "WITH_VALUES".
  Definition nondescriptor_with_values_is_method : bool :=
    false.
  Definition nondescriptor_with_values_install_line : nat := 1290.
  Definition nondescriptor_with_values_target_expression : string :=
    "is_method ? LOAD_ATTR_METHOD_WITH_VALUES : LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES".
  Definition nondescriptor_with_values_branch_conditions : list string :=
    ["tp_flags & Py_TPFLAGS_INLINE_VALUES"; "is_method"].
  Definition nondescriptor_with_values_branch_directions : list bool :=
    [true; false].
  Definition nondescriptor_with_values_cache_offsets : list nat :=
    [1; 3; 5].
  Definition nondescriptor_with_values_cache_sizes : list nat :=
    [2; 2; 4].
  Definition nondescriptor_with_values_layout_fields : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition nondescriptor_with_values_written_values : list string :=
    ["tp_version"; "shared_keys_version"; "descr"].
  Definition nondescriptor_with_values_execution_names : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition nondescriptor_with_values_execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "! FT_ATOMIC_LOAD_UINT8 ( ivs -> valid )"; "FT_ATOMIC_LOAD_UINT32_RELAXED ( keys -> dk_version ) != keys_version"].

  Definition method_no_dict_profile : string := "NO_DICT".
  Definition method_no_dict_is_method : bool :=
    true.
  Definition method_no_dict_install_line : nat := 1305.
  Definition method_no_dict_target_expression : string :=
    "is_method ? LOAD_ATTR_METHOD_NO_DICT : LOAD_ATTR_NONDESCRIPTOR_NO_DICT".
  Definition method_no_dict_branch_conditions : list string :=
    ["tp_flags & Py_TPFLAGS_INLINE_VALUES"; "dictoffset == 0"; "is_method"].
  Definition method_no_dict_branch_directions : list bool :=
    [false; true; true].
  Definition method_no_dict_cache_offsets : list nat :=
    [1; 5].
  Definition method_no_dict_cache_sizes : list nat :=
    [2; 4].
  Definition method_no_dict_layout_fields : list string :=
    ["type_version"; "descr"].
  Definition method_no_dict_written_values : list string :=
    ["tp_version"; "descr"].
  Definition method_no_dict_execution_names : list string :=
    ["type_version"; "descr"].
  Definition method_no_dict_execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"].

  Definition nondescriptor_no_dict_profile : string := "NO_DICT".
  Definition nondescriptor_no_dict_is_method : bool :=
    false.
  Definition nondescriptor_no_dict_install_line : nat := 1305.
  Definition nondescriptor_no_dict_target_expression : string :=
    "is_method ? LOAD_ATTR_METHOD_NO_DICT : LOAD_ATTR_NONDESCRIPTOR_NO_DICT".
  Definition nondescriptor_no_dict_branch_conditions : list string :=
    ["tp_flags & Py_TPFLAGS_INLINE_VALUES"; "dictoffset == 0"; "is_method"].
  Definition nondescriptor_no_dict_branch_directions : list bool :=
    [false; true; false].
  Definition nondescriptor_no_dict_cache_offsets : list nat :=
    [1; 5].
  Definition nondescriptor_no_dict_cache_sizes : list nat :=
    [2; 4].
  Definition nondescriptor_no_dict_layout_fields : list string :=
    ["type_version"; "descr"].
  Definition nondescriptor_no_dict_written_values : list string :=
    ["tp_version"; "descr"].
  Definition nondescriptor_no_dict_execution_names : list string :=
    ["type_version"; "descr"].
  Definition nondescriptor_no_dict_execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"].

  Definition method_lazy_dict_profile : string := "LAZY_DICT".
  Definition method_lazy_dict_is_method : bool :=
    true.
  Definition method_lazy_dict_install_line : nat := 1320.
  Definition method_lazy_dict_target_expression : string :=
    "LOAD_ATTR_METHOD_LAZY_DICT".
  Definition method_lazy_dict_branch_conditions : list string :=
    ["tp_flags & Py_TPFLAGS_INLINE_VALUES"; "dictoffset == 0"; "is_method"].
  Definition method_lazy_dict_branch_directions : list bool :=
    [false; false; true].
  Definition method_lazy_dict_cache_offsets : list nat :=
    [1; 3; 5].
  Definition method_lazy_dict_cache_sizes : list nat :=
    [2; 1; 4].
  Definition method_lazy_dict_layout_fields : list string :=
    ["type_version"; "dict_offset"; "descr"].
  Definition method_lazy_dict_written_values : list string :=
    ["tp_version"; "( uint16_t ) dictoffset"; "descr"].
  Definition method_lazy_dict_execution_names : list string :=
    ["type_version"; "dictoffset"; "descr"].
  Definition method_lazy_dict_execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "dict != NULL"].

  Record InstalledInput (kind : specialization_kind) : Type := {
    installed_type_version : nat;
    installed_keys_version : nat;
    installed_dict_offset : nat;
    installed_descriptor : nat;
    installed_state : State;
    installed_type_version_nonzero : installed_type_version <> 0;
    installed_hybrid_contract :
      cache_sound
        {| cache_kind := kind;
           expected_type_version := installed_type_version;
           expected_keys_version := installed_keys_version;
           cached_dict_offset := installed_dict_offset;
           cached_descriptor := installed_descriptor |}
        installed_state;
  }.

  Arguments installed_type_version {kind} _.
  Arguments installed_keys_version {kind} _.
  Arguments installed_dict_offset {kind} _.
  Arguments installed_descriptor {kind} _.
  Arguments installed_state {kind} _.
  Arguments installed_type_version_nonzero {kind} _.
  Arguments installed_hybrid_contract {kind} _.

  Definition installed_cache {kind} (input : InstalledInput kind) : Cache :=
    {| cache_kind := kind;
       expected_type_version := installed_type_version input;
       expected_keys_version := installed_keys_version input;
       cached_dict_offset := installed_dict_offset input;
       cached_descriptor := installed_descriptor input |}.

  Theorem installed_cache_sound :
    forall kind (input : InstalledInput kind),
      cache_sound (installed_cache input) (installed_state input).
  Proof. intros kind input. exact (installed_hybrid_contract input). Qed.

  Definition remaining_trusted_contracts : list string :=
    ["descriptor-classification+type-version-invalidation"; "borrowed-descriptor-lifetime-under-mro-invalidation"; "instance-dict-layout+keys-version-invalidation"].
End LoadAttrMethodConstructionExtracted__artifact_4693fac52f20efc4cd54.

Print Assumptions LoadAttrMethodConstructionExtracted__artifact_4693fac52f20efc4cd54.installed_cache_sound.
