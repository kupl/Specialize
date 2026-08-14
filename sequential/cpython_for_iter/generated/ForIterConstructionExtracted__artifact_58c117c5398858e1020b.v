(** Generated from name-independent typed SourceEffectIR evidence.
    Concrete provider names below are diagnostic provenance only.
    CPython 3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.

Module ForIterConstructionExtracted__artifact_58c117c5398858e1020b.
  Import CPythonForIter.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_ForIter".
  Definition generic_source_file : string :=
    "Python/ceval.c".
  Definition generic_function : string := "_PyForIter_VirtualIteratorNext".
  Definition marker_origin_function : string :=
    "_PyEval_GetIter".

  Definition generator_frame_step_install_line : nat := 2733.
  Definition generator_frame_step_source_target : string := "FOR_ITER_GEN".
  Definition generator_frame_step_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp == & PyRangeIter_Type"; "tp == & PyGen_Type && oparg <= SHRT_MAX"].
  Definition generator_frame_step_branch_directions : list bool :=
    [true; false; true].
  Definition list_iterator_step_install_line : nat := 2746.
  Definition list_iterator_step_source_target : string := "FOR_ITER_LIST".
  Definition list_iterator_step_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp -> _tp_iteritem != NULL"; "tp == & PyList_Type"].
  Definition list_iterator_step_branch_directions : list bool :=
    [false; true; true].
  Definition range_iterator_step_install_line : nat := 2722.
  Definition range_iterator_step_source_target : string := "FOR_ITER_RANGE".
  Definition range_iterator_step_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp == & PyRangeIter_Type"].
  Definition range_iterator_step_branch_directions : list bool :=
    [true; true].
  Definition tuple_iterator_step_install_line : nat := 2750.
  Definition tuple_iterator_step_source_target : string := "FOR_ITER_TUPLE".
  Definition tuple_iterator_step_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp -> _tp_iteritem != NULL"; "tp == & PyList_Type"; "tp == & PyTuple_Type"].
  Definition tuple_iterator_step_branch_directions : list bool :=
    [false; true; false; true].
  Definition virtual_iteritem_step_install_line : nat := 2754.
  Definition virtual_iteritem_step_source_target : string := "FOR_ITER_VIRTUAL".
  Definition virtual_iteritem_step_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"].
  Definition virtual_iteritem_step_branch_directions : list bool :=
    [false].

  Definition generic_next_line : nat := 3740.
  Definition selector_line : nat := 3744.
  Definition marker_origin_line : nat := 1118.

  Inductive SuccessfulSourcePath : ForIterKind -> Prop :=
  | source_generator_frame_step_path : SuccessfulSourcePath IterGen
  | source_list_iterator_step_path : SuccessfulSourcePath IterList
  | source_range_iterator_step_path : SuccessfulSourcePath IterRange
  | source_tuple_iterator_step_path : SuccessfulSourcePath IterTuple
  | source_virtual_iteritem_step_path : SuccessfulSourcePath IterVirtual.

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
End ForIterConstructionExtracted__artifact_58c117c5398858e1020b.

Print Assumptions ForIterConstructionExtracted__artifact_58c117c5398858e1020b.source_installation_sound.
Print Assumptions ForIterConstructionExtracted__artifact_58c117c5398858e1020b.source_generic_step_sound.
