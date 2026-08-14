(** Generated from semantic STORE_ATTR construction components
    in CPython 3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module StoreAttrConstructionExtracted__artifact_39c93cb4fe63f93783d0.
  Import CPythonStoreAttr.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition construction_source_files : list string :=
    ["Python/specialize.c"].
  Definition execution_source_file : string :=
    "Python/bytecodes.c".
  Definition layout_source_file : string :=
    "Include/internal/pycore_code.h".
  Definition semantic_variants : list string :=
    ["managed-inline-mutation"; "materialized-dict-hint-mutation"; "object-slot-mutation"].
  Definition installation_lines : list nat :=
    [658; 690; 1087].
  Definition cache_field_names : list string :=
    ["counter"; "version"; "index"].
  Definition cache_offsets : list nat :=
    [0; 1; 3].
  Definition cache_sizes : list nat :=
    [1; 2; 1].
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
End StoreAttrConstructionExtracted__artifact_39c93cb4fe63f93783d0.

Print Assumptions StoreAttrConstructionExtracted__artifact_39c93cb4fe63f93783d0.installed_cache_sound.
Print Assumptions
  StoreAttrConstructionExtracted__artifact_39c93cb4fe63f93783d0.instance_value_installed_cache_sound.
Print Assumptions
  StoreAttrConstructionExtracted__artifact_39c93cb4fe63f93783d0.with_hint_installed_cache_sound.
