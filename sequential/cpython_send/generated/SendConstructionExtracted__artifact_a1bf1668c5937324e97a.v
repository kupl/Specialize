(** Generated from [_Py_Specialize_Send],
    [_SEND], [_PyEval_GetIter], and
    [Python/codegen.c:5376-5527] in CPython 3.15.0rc1+dev
    (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.

Module SendConstructionExtracted__artifact_a1bf1668c5937324e97a.
  Import CPythonSend.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_Send".
  Definition generic_source_file : string :=
    "Python/bytecodes.c".
  Definition generic_op : string := "_SEND".

  Definition async_generator_asend_install_line : nat := 2785.
  Definition async_generator_asend_branch_conditions : list string :=
    ["tp == & PyGen_Type || tp == & PyCoro_Type"; "tp -> _tp_iteritem != NULL"; "tp == & _PyAsyncGenASend_Type"].
  Definition async_generator_asend_branch_directions : list bool :=
    [false; false; true].
  Definition generator_frame_entry_install_line : nat := 2777.
  Definition generator_frame_entry_branch_conditions : list string :=
    ["tp == & PyGen_Type || tp == & PyCoro_Type"; "! _PyInterpreterState_IsSpecializationEnabled ( _PyInterpreterState_GET ( ) )"].
  Definition generator_frame_entry_branch_directions : list bool :=
    [true; false].
  Definition virtual_indexed_send_install_line : nat := 2781.
  Definition virtual_indexed_send_branch_conditions : list string :=
    ["tp == & PyGen_Type || tp == & PyCoro_Type"; "tp -> _tp_iteritem != NULL"].
  Definition virtual_indexed_send_branch_directions : list bool :=
    [false; true].

  Definition generic_op_line : nat := 1676.
  Definition generic_generator_line : nat := 1679.
  Definition generic_virtual_line : nat := 1696.
  Definition get_iter_tagged_zero_line : nat :=
    1118.
  Definition await_case_line : nat := 5376.
  Definition await_null_push_line : nat := 5376.

  Inductive SuccessfulSourcePath : SendKind -> Prop :=
  | source_async_generator_asend_path : SuccessfulSourcePath SendAsyncGen
  | source_generator_frame_entry_path : SuccessfulSourcePath SendGen
  | source_virtual_indexed_send_path : SuccessfulSourcePath SendVirtual.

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
End SendConstructionExtracted__artifact_a1bf1668c5937324e97a.

Print Assumptions SendConstructionExtracted__artifact_a1bf1668c5937324e97a.source_installation_sound.
Print Assumptions SendConstructionExtracted__artifact_a1bf1668c5937324e97a.source_generic_step_sound.
