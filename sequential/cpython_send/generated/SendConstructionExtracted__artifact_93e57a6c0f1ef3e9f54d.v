(** Generated from [_Py_Specialize_Send],
    [_SEND], [], and
    [Python/codegen.c:5175-5325] in CPython 3.14.6
    (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.

Module SendConstructionExtracted__artifact_93e57a6c0f1ef3e9f54d.
  Import CPythonSend.

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_Send".
  Definition generic_source_file : string :=
    "Python/bytecodes.c".
  Definition generic_op : string := "_SEND".

  Definition generator_frame_entry_install_line : nat := 2978.
  Definition generator_frame_entry_branch_conditions : list string :=
    ["tp == & PyGen_Type || tp == & PyCoro_Type"; "_PyInterpreterState_GET ( ) -> eval_frame"].
  Definition generator_frame_entry_branch_directions : list bool :=
    [true; false].

  Definition generic_op_line : nat := 1297.
  Definition generic_generator_line : nat := 1301.
  Definition generic_virtual_line : nat := 1319.
  Definition get_iter_tagged_zero_line : nat :=
    0.
  Definition await_case_line : nat := 5175.
  Definition await_null_push_line : nat := 0.

  Inductive SuccessfulSourcePath : SendKind -> Prop :=
  | source_generator_frame_entry_path : SuccessfulSourcePath SendGen.

  Record InstalledInput (kind : SendKind) : Type := {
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

  (** Emitted only after checking the ordered generator/virtual/_PyIter_Send
      generic branches, their error/return distinctions, all ordered
      installer fallthrough facts, GET_ITER's tagged marker, and the compiler
      await path's explicit PUSH_NULL. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_send kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_send kind (installed_state kind input))
        (generic_send (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply send_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End SendConstructionExtracted__artifact_93e57a6c0f1ef3e9f54d.

Print Assumptions SendConstructionExtracted__artifact_93e57a6c0f1ef3e9f54d.source_installation_sound.
Print Assumptions SendConstructionExtracted__artifact_93e57a6c0f1ef3e9f54d.source_generic_step_sound.
