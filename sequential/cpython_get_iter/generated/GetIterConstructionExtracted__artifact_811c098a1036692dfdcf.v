(** Generated from [_Py_Specialize_GetIter] and
    [_PyEval_GetIter] in CPython 3.16.0a0
    (198a83581cfdcf9f6c4050e3d1567ab49af754eb). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GetIterConstructionExtracted__artifact_811c098a1036692dfdcf.
  Import CPythonGetIter.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "198a83581cfdcf9f6c4050e3d1567ab49af754eb".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_GetIter".
  Definition generic_source_file : string :=
    "Python/ceval.c".
  Definition generic_function : string := "_PyEval_GetIter".

  Definition virtual_install_line : nat :=
    2942.
  Definition virtual_branch_conditions : list string :=
    ["tp -> _tp_iteritem != NULL"].
  Definition virtual_branch_directions : list bool :=
    [true].
  Definition self_install_line : nat :=
    2946.
  Definition self_branch_conditions : list string :=
    ["tp -> _tp_iteritem != NULL"; "tp -> tp_iter == PyObject_SelfIter"].
  Definition self_branch_directions : list bool :=
    [false; true].

  Definition generic_virtual_line : nat :=
    1120.
  Definition generic_null_assignment_line : nat :=
    1125.
  Definition generic_self_line : nat := 1126.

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
End GetIterConstructionExtracted__artifact_811c098a1036692dfdcf.

Print Assumptions GetIterConstructionExtracted__artifact_811c098a1036692dfdcf.source_installation_sound.
Print Assumptions
  GetIterConstructionExtracted__artifact_811c098a1036692dfdcf.source_generic_branch_order_sound.
