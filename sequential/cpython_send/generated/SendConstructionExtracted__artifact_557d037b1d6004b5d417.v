(** Generated from [_Py_Specialize_Send],
    [_SEND], [_PyEval_GetIter], and
    [codegen_visit_expr_impl] in CPython 3.16.0a0
    (8ed1479619a3487af72a7c44bf61c9711370d4da). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.

Module SendConstructionExtracted__artifact_557d037b1d6004b5d417.
  Import CPythonSend.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "8ed1479619a3487af72a7c44bf61c9711370d4da".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_Send".
  Definition generic_source_file : string :=
    "Python/bytecodes.c".
  Definition generic_op : string := "_SEND".

  Definition gen_install_line : nat := 2755.
  Definition gen_branch_conditions : list string :=
    ["tp == & PyGen_Type || tp == & PyCoro_Type"].
  Definition gen_branch_directions : list bool :=
    [true].
  Definition virtual_install_line : nat := 2759.
  Definition virtual_branch_conditions : list string :=
    ["tp == & PyGen_Type || tp == & PyCoro_Type"; "tp -> _tp_iteritem != NULL"].
  Definition virtual_branch_directions : list bool :=
    [false; true].
  Definition async_gen_install_line : nat := 2763.
  Definition async_gen_branch_conditions : list string :=
    ["tp == & PyGen_Type || tp == & PyCoro_Type"; "tp -> _tp_iteritem != NULL"; "tp == & _PyAsyncGenASend_Type"].
  Definition async_gen_branch_directions : list bool :=
    [false; false; true].

  Definition generic_op_line : nat := 1671.
  Definition generic_generator_line : nat := 1674.
  Definition generic_virtual_line : nat := 1691.
  Definition get_iter_tagged_zero_line : nat :=
    1120.
  Definition await_case_line : nat := 5541.
  Definition await_null_push_line : nat := 5544.

  Inductive SuccessfulSourcePath : SendKind -> Prop :=
  | source_gen_path : SuccessfulSourcePath SendGen
  | source_virtual_path : SuccessfulSourcePath SendVirtual
  | source_async_gen_path : SuccessfulSourcePath SendAsyncGen.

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
End SendConstructionExtracted__artifact_557d037b1d6004b5d417.

Print Assumptions SendConstructionExtracted__artifact_557d037b1d6004b5d417.source_installation_sound.
Print Assumptions SendConstructionExtracted__artifact_557d037b1d6004b5d417.source_generic_step_sound.
