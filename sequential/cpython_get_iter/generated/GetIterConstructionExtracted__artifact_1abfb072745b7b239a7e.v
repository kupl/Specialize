(** Generated from [_Py_Specialize_GetIter] and
    [_PyEval_GetIter] in CPython 3.15.0rc1+dev
    (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GetIterConstructionExtracted__artifact_1abfb072745b7b239a7e.
  Import CPythonGetIter.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_GetIter".
  Definition generic_source_file : string :=
    "Python/ceval.c".
  Definition generic_function : string := "_PyEval_GetIter".

  Definition virtual_install_line : nat :=
    2964.
  Definition virtual_branch_conditions : list string :=
    ["tp -> _tp_iteritem != NULL"].
  Definition virtual_branch_directions : list bool :=
    [true].
  Definition self_install_line : nat :=
    2968.
  Definition self_branch_conditions : list string :=
    ["tp -> _tp_iteritem != NULL"; "tp -> tp_iter == PyObject_SelfIter"].
  Definition self_branch_directions : list bool :=
    [false; true].

  Definition generic_virtual_line : nat :=
    1121.
  Definition generic_null_assignment_line : nat :=
    1126.
  Definition generic_self_line : nat := 1127.

  Inductive SuccessfulSourcePath : GetIterKind -> Prop :=
  | source_self_path : SuccessfulSourcePath IterSelf
  | source_virtual_path : SuccessfulSourcePath IterVirtual.

  Record InstalledInput (kind : GetIterKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_type_relation : installation_precondition kind installed_state;
  }.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_type_relation kind input). Qed.

  (** The code generator only emits this lemma after structurally checking
      both early-return branches and their marker assignments in
      [_PyEval_GetIter]. *)
  Theorem source_generic_branch_order_sound :
    forall kind (input : InstalledInput kind),
      guard_get_iter kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_get_iter kind (installed_state kind input))
        (generic_get_iter (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply get_iter_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End GetIterConstructionExtracted__artifact_1abfb072745b7b239a7e.

Print Assumptions GetIterConstructionExtracted__artifact_1abfb072745b7b239a7e.source_installation_sound.
Print Assumptions
  GetIterConstructionExtracted__artifact_1abfb072745b7b239a7e.source_generic_branch_order_sound.
