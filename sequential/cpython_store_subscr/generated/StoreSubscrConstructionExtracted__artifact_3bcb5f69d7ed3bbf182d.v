(** Generated from semantic SourceEffectIR components in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Concrete source names below are
    diagnostic provenance only. Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.

Module StoreSubscrConstructionExtracted__artifact_3bcb5f69d7ed3bbf182d.
  Import CPythonStoreSubscr.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_StoreSubscr".
  Definition generic_source_file : string :=
    "Python/bytecodes.c".
  Definition generic_op : string := "_STORE_SUBSCR".
  Definition generic_op_line : nat := 1405.
  Definition generic_setitem_line : nat := 1407.
  Definition generic_decref_line : nat := 1408.
  Definition generic_error_line : nat := 1409.

  Definition native_dict_store_slot_mutation_install_line : nat := 1619.
  Definition native_dict_store_slot_mutation_branch_conditions : list string :=
    ["container_type -> tp_as_mapping != NULL && container_type -> tp_as_mapping -> mp_ass_subscript == _PyDict_StoreSubscript"].
  Definition native_dict_store_slot_mutation_branch_directions : list bool :=
    [true].
  Definition native_dict_store_slot_mutation_fast_line : nat := 1448.
  Definition exact_list_compact_index_mutation_install_line : nat := 1596.
  Definition exact_list_compact_index_mutation_branch_conditions : list string :=
    ["container_type == & PyList_Type"; "PyLong_CheckExact ( sub )"; "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub ) && ( ( PyLongObject * ) sub ) -> long_value . ob_digit [ 0 ] < ( size_t ) PyList_GET_SIZE ( container )"].
  Definition exact_list_compact_index_mutation_branch_directions : list bool :=
    [true; true; true].
  Definition exact_list_compact_index_mutation_fast_line : nat := 1414.

  Inductive SuccessfulSourcePath : StoreSubscrKind -> Prop :=
  | source_native_dict_store_slot_mutation_path : SuccessfulSourcePath StoreDict
  | source_exact_list_compact_index_mutation_path : SuccessfulSourcePath StoreListInt.

  Record InstalledInput (kind : StoreSubscrKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact I. Qed.

  (** Emitted after checking the complete installer, generic assignment,
      ownership/error ordering, and selected list/dict action-effect graphs. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_store_subscr kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_store_subscr kind (installed_state kind input))
        (generic_store_subscr (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply store_subscr_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End StoreSubscrConstructionExtracted__artifact_3bcb5f69d7ed3bbf182d.

Print Assumptions
  StoreSubscrConstructionExtracted__artifact_3bcb5f69d7ed3bbf182d.source_installation_sound.
Print Assumptions
  StoreSubscrConstructionExtracted__artifact_3bcb5f69d7ed3bbf182d.source_generic_step_sound.
