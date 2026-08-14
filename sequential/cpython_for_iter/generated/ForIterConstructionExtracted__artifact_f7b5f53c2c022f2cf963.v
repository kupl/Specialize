(** Generated from name-independent typed SourceEffectIR evidence.
    Concrete provider names below are diagnostic provenance only.
    CPython 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.

Module ForIterConstructionExtracted__artifact_f7b5f53c2c022f2cf963.
  Import CPythonForIter.

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_ForIter".
  Definition generic_source_file : string :=
    "Python/bytecodes.c".
  Definition generic_function : string := "_FOR_ITER".
  Definition marker_origin_function : string :=
    "GET_ITER".

  Definition generator_frame_step_install_line : nat := 2955.
  Definition generator_frame_step_source_target : string := "FOR_ITER_GEN".
  Definition generator_frame_step_branch_conditions : list string :=
    ["tp == & PyListIter_Type"; "tp == & PyTupleIter_Type"; "tp == & PyRangeIter_Type"; "tp == & PyGen_Type && oparg <= SHRT_MAX"].
  Definition generator_frame_step_branch_directions : list bool :=
    [false; false; false; true].
  Definition list_iterator_step_install_line : nat := 2935.
  Definition list_iterator_step_source_target : string := "FOR_ITER_LIST".
  Definition list_iterator_step_branch_conditions : list string :=
    ["tp == & PyListIter_Type"].
  Definition list_iterator_step_branch_directions : list bool :=
    [true].
  Definition range_iterator_step_install_line : nat := 2943.
  Definition range_iterator_step_source_target : string := "FOR_ITER_RANGE".
  Definition range_iterator_step_branch_conditions : list string :=
    ["tp == & PyListIter_Type"; "tp == & PyTupleIter_Type"; "tp == & PyRangeIter_Type"].
  Definition range_iterator_step_branch_directions : list bool :=
    [false; false; true].
  Definition tuple_iterator_step_install_line : nat := 2939.
  Definition tuple_iterator_step_source_target : string := "FOR_ITER_TUPLE".
  Definition tuple_iterator_step_branch_conditions : list string :=
    ["tp == & PyListIter_Type"; "tp == & PyTupleIter_Type"].
  Definition tuple_iterator_step_branch_directions : list bool :=
    [false; true].

  Definition generic_next_line : nat := 3146.
  Definition selector_line : nat := 3156.
  Definition marker_origin_line : nat := 3079.

  Inductive SuccessfulSourcePath : ForIterKind -> Prop :=
  | source_generator_frame_step_path : SuccessfulSourcePath IterGen
  | source_list_iterator_step_path : SuccessfulSourcePath IterList
  | source_range_iterator_step_path : SuccessfulSourcePath IterRange
  | source_tuple_iterator_step_path : SuccessfulSourcePath IterTuple.

  Record InstalledInput (kind : ForIterKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_protocol_relation :
      installation_precondition kind installed_state;
  }.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof.
    intros kind input. exact (installed_protocol_relation kind input).
  Qed.

  (** Emitted only after checking the typed producer/consumer protocol,
      observable outcome boundaries, action effects, and dataflow binding. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_for_iter kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_for_iter kind (installed_state kind input))
        (generic_for_iter (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply for_iter_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End ForIterConstructionExtracted__artifact_f7b5f53c2c022f2cf963.

Print Assumptions ForIterConstructionExtracted__artifact_f7b5f53c2c022f2cf963.source_installation_sound.
Print Assumptions ForIterConstructionExtracted__artifact_f7b5f53c2c022f2cf963.source_generic_step_sound.
