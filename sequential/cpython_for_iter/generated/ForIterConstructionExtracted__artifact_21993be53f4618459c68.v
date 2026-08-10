(** Generated from [_Py_Specialize_ForIter],
    [_PyForIter_VirtualIteratorNext], and [_PyEval_GetIter] in CPython
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.

Module ForIterConstructionExtracted__artifact_21993be53f4618459c68.
  Import CPythonForIter.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_ForIter".
  Definition generic_source_file : string :=
    "Python/ceval.c".
  Definition generic_function : string := "_PyForIter_VirtualIteratorNext".
  Definition marker_origin_function : string :=
    "_PyEval_GetIter".

  Definition range_install_line : nat := 2722.
  Definition range_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp == & PyRangeIter_Type"].
  Definition range_branch_directions : list bool :=
    [true; true].
  Definition gen_install_line : nat := 2733.
  Definition gen_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp == & PyRangeIter_Type"; "tp == & PyGen_Type && oparg <= SHRT_MAX"].
  Definition gen_branch_directions : list bool :=
    [true; false; true].
  Definition list_install_line : nat := 2746.
  Definition list_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp -> _tp_iteritem != NULL"; "tp == & PyList_Type"].
  Definition list_branch_directions : list bool :=
    [false; true; true].
  Definition tuple_install_line : nat := 2750.
  Definition tuple_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"; "tp -> _tp_iteritem != NULL"; "tp == & PyList_Type"; "tp == & PyTuple_Type"].
  Definition tuple_branch_directions : list bool :=
    [false; true; false; true].
  Definition virtual_install_line : nat := 2754.
  Definition virtual_branch_conditions : list string :=
    ["PyStackRef_IsNull ( null_or_index )"].
  Definition virtual_branch_directions : list bool :=
    [false].

  Definition generic_next_line : nat := 3740.
  Definition tagged_selector_line : nat := 3744.
  Definition get_iter_virtual_line : nat := 1121.

  Inductive SuccessfulSourcePath : ForIterKind -> Prop :=
  | source_list_path : SuccessfulSourcePath IterList
  | source_tuple_path : SuccessfulSourcePath IterTuple
  | source_range_path : SuccessfulSourcePath IterRange
  | source_gen_path : SuccessfulSourcePath IterGen
  | source_virtual_path : SuccessfulSourcePath IterVirtual.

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

  (** Emitted only after checking the tagged/NULL selector, the virtual
      error-versus-exhaustion split, tagged-index update, tp_iternext call,
      StopIteration clearing, and the GET_ITER tagged-marker producer. *)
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
End ForIterConstructionExtracted__artifact_21993be53f4618459c68.

Print Assumptions ForIterConstructionExtracted__artifact_21993be53f4618459c68.source_installation_sound.
Print Assumptions ForIterConstructionExtracted__artifact_21993be53f4618459c68.source_generic_step_sound.
