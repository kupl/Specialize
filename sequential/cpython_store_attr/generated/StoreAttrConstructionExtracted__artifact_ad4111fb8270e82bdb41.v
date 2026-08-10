(** Generated from STORE_ATTR construction, cache layout, and execution
    sources in CPython 3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module StoreAttrConstructionExtracted__artifact_ad4111fb8270e82bdb41.
  Import CPythonStoreAttr.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition construction_source_file : string :=
    "Python/specialize.c".
  Definition execution_source_file : string :=
    "Python/bytecodes.c".
  Definition layout_source_file : string :=
    "Include/internal/pycore_code.h".
  Definition construction_function : string :=
    "_Py_Specialize_StoreAttr".
  Definition construction_case : string := "OBJECT_SLOT".
  Definition construction_source_line : nat := 1062.
  Definition install_source_line : nat := 1087.
  Definition descriptor_analysis_function : string :=
    "analyze_descriptor_store".
  Definition cache_field_names : list string :=
    ["counter"; "version"; "index"].
  Definition cache_offsets : list nat := [0; 1; 3].
  Definition cache_sizes : list nat := [1; 2; 1].
  Definition cache_written_values : list string :=
    ["tp_version"; "( uint16_t ) offset"].
  Definition execution_cache_names : list string :=
    ["type_version"; "index"].
  Definition construction_checks : list string :=
    ["! _PyType_IsReady ( type )"; "PyModule_CheckExact ( owner )"; "tp_version == 0"; "! PyObject_TypeCheck ( owner , member -> d_common . d_type )"; "dmem -> flags & _Py_AFTER_ITEMS"; "dmem -> flags & Py_READONLY"; "offset != ( uint16_t ) offset"].
  Definition construction_assertions : list string :=
    ["dmem -> type == Py_T_OBJECT_EX || dmem -> type == _Py_T_OBJECT"; "offset > 0"].
  Definition execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "! LOCK_OBJECT ( owner_o )"].
  Definition instance_value_construction_function : string :=
    "specialize_dict_access_inline".
  Definition instance_value_construction_source_line : nat :=
    633.
  Definition instance_value_install_source_line : nat :=
    658.
  Definition instance_value_target_origin_line : nat :=
    1114.
  Definition instance_value_target_origin_cases : list string :=
    ["ABSENT"].
  Definition instance_value_routing_conditions : list string :=
    ["( type -> tp_flags & Py_TPFLAGS_MANAGED_DICT ) == 0"; "type -> tp_flags & Py_TPFLAGS_INLINE_VALUES && FT_ATOMIC_LOAD_UINT8 ( _PyObject_InlineValues ( owner ) -> valid ) && ! ( base_op == STORE_ATTR && _PyObject_GetManagedDict ( owner ) != NULL )"; "dict == NULL"].
  Definition instance_value_routing_branches : list bool :=
    [false; true; true].
  Definition instance_value_construction_checks : list string :=
    ["index == DKIX_EMPTY"; "offset != ( uint16_t ) offset"].
  Definition instance_value_cache_written_values : list string :=
    ["tp_version"; "( uint16_t ) offset"].
  Definition instance_value_execution_cache_names : list string :=
    ["type_version"; "offset"].
  Definition instance_value_execution_guards : list string :=
    ["! LOCK_OBJECT ( PyStackRef_AsPyObjectBorrow ( value ) )"; "FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "_PyObject_GetManagedDict ( owner_o ) || ! FT_ATOMIC_LOAD_UINT8 ( _PyObject_InlineValues ( owner_o ) -> valid )"].
  Definition instance_value_guard_stack_offsets : list (list nat) :=
    [[0]; [0]; [0]].
  Definition with_hint_construction_function : string :=
    "specialize_dict_access_hint".
  Definition with_hint_construction_source_line : nat :=
    663.
  Definition with_hint_install_source_line : nat :=
    690.
  Definition with_hint_target_origin_line : nat :=
    1114.
  Definition with_hint_target_origin_cases : list string :=
    ["ABSENT"].
  Definition with_hint_routing_conditions : list string :=
    ["( type -> tp_flags & Py_TPFLAGS_MANAGED_DICT ) == 0"; "type -> tp_flags & Py_TPFLAGS_INLINE_VALUES && FT_ATOMIC_LOAD_UINT8 ( _PyObject_InlineValues ( owner ) -> valid ) && ! ( base_op == STORE_ATTR && _PyObject_GetManagedDict ( owner ) != NULL )"; "dict == NULL || ! PyDict_CheckExact ( dict )"].
  Definition with_hint_routing_branches : list bool :=
    [false; false; false].
  Definition with_hint_construction_checks : list string :=
    ["_PyDict_HasSplitTable ( dict )"; "index != ( uint16_t ) index"].
  Definition with_hint_cache_written_values : list string :=
    ["tp_version"; "( uint16_t ) index"].
  Definition with_hint_execution_cache_names : list string :=
    ["type_version"; "hint"].
  Definition with_hint_execution_guards : list string :=
    ["FT_ATOMIC_LOAD_UINT_RELAXED ( tp -> tp_version_tag ) != type_version"; "dict == NULL"; "! LOCK_OBJECT ( dict )"; "hint >= ( size_t ) dict -> ma_keys -> dk_nentries || dict -> ma_keys -> dk_kind != DICT_KEYS_UNICODE"; "ep -> me_key != name"; "old_value == NULL"].
  Definition with_hint_guard_stack_offsets : list (list nat) :=
    [[0]; [1; 0]; [1; 0]; [1; 0]; [1; 0]; [1; 0]].
  Definition remaining_trusted_contracts : list string :=
    ["descriptor-store-classification+type-version-invalidation"; "object-slot-offset+raw-pointer-write"; "managed-inline-layout+insertion-order"; "managed-dict-routing+hint-name-index-stability"; "reference-counting+free-threaded-lock-effects"].

  Definition type_version_slot_contract
      (version offset : nat) (s : State) : Prop :=
    cache_sound
      {| expected_type_version := version; cached_offset := offset |} s.

  Record InstalledInput : Type := {
    installed_type_version : nat;
    installed_offset : nat;
    installed_state : State;
    installed_version_nonzero : installed_type_version <> 0;
    installed_routing_contract :
      type_version_slot_contract
        installed_type_version installed_offset installed_state;
  }.

  Definition installed_cache (input : InstalledInput) : Cache :=
    {| expected_type_version := installed_type_version input;
       cached_offset := installed_offset input |}.

  Theorem installed_cache_sound :
    forall input, cache_sound (installed_cache input) (installed_state input).
  Proof. intros input. exact (installed_routing_contract input). Qed.

  Definition type_version_instance_value_contract
      (version offset : nat) (s : State) : Prop :=
    instance_value_cache_sound
      {| expected_type_version := version; cached_offset := offset |} s.

  Record InstanceValueInstalledInput : Type := {
    instance_value_installed_type_version : nat;
    instance_value_installed_offset : nat;
    instance_value_installed_state : State;
    instance_value_installed_version_nonzero :
      instance_value_installed_type_version <> 0;
    instance_value_installed_routing_contract :
      type_version_instance_value_contract
        instance_value_installed_type_version
        instance_value_installed_offset
        instance_value_installed_state;
  }.

  Definition instance_value_installed_cache
      (input : InstanceValueInstalledInput) : Cache :=
    {| expected_type_version :=
          instance_value_installed_type_version input;
       cached_offset := instance_value_installed_offset input |}.

  Theorem instance_value_installed_cache_sound :
    forall input,
      instance_value_cache_sound
        (instance_value_installed_cache input)
        (instance_value_installed_state input).
  Proof.
    intros input. exact (instance_value_installed_routing_contract input).
  Qed.

  Definition type_version_with_hint_contract
      (version hint_index : nat) (s : State) : Prop :=
    with_hint_cache_sound
      {| expected_type_version := version; cached_offset := hint_index |} s.

  Record WithHintInstalledInput : Type := {
    with_hint_installed_type_version : nat;
    with_hint_installed_hint : nat;
    with_hint_installed_state : State;
    with_hint_installed_version_nonzero :
      with_hint_installed_type_version <> 0;
    with_hint_installed_routing_contract :
      type_version_with_hint_contract
        with_hint_installed_type_version
        with_hint_installed_hint
        with_hint_installed_state;
  }.

  Definition with_hint_installed_cache
      (input : WithHintInstalledInput) : Cache :=
    {| expected_type_version := with_hint_installed_type_version input;
       cached_offset := with_hint_installed_hint input |}.

  Theorem with_hint_installed_cache_sound :
    forall input,
      with_hint_cache_sound
        (with_hint_installed_cache input)
        (with_hint_installed_state input).
  Proof. intros input. exact (with_hint_installed_routing_contract input). Qed.
End StoreAttrConstructionExtracted__artifact_ad4111fb8270e82bdb41.

Print Assumptions StoreAttrConstructionExtracted__artifact_ad4111fb8270e82bdb41.installed_cache_sound.
Print Assumptions
  StoreAttrConstructionExtracted__artifact_ad4111fb8270e82bdb41.instance_value_installed_cache_sound.
Print Assumptions
  StoreAttrConstructionExtracted__artifact_ad4111fb8270e82bdb41.with_hint_installed_cache_sound.
