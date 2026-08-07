(** Generated from one source-isolated CPython CALL capability.
    3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module CallFixedPurposeOneArgConstructionExtracted__artifact_6c6dc6ddb3310e50445c.
  Import CPythonCallFixedPurpose.

  Definition source_version : string := "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".

  Inductive SuccessfulFixedPurposeSourcePath : FixedPurposeKind -> Type :=
  | BuiltinOSourcePath : SuccessfulFixedPurposeSourcePath CallBuiltinO
  | LenSourcePath : SuccessfulFixedPurposeSourcePath CallLen.
  Record FixedPurposeInstalledInput (kind : FixedPurposeKind) : Type := {
    installed_fixed_source_path : SuccessfulFixedPurposeSourcePath kind;
    installed_fixed_state : FixedPurposeState;
    installed_fixed_source_precondition :
      fixed_source_precondition kind installed_fixed_state;
    installed_fixed_direct_contract :
      fixed_direct_contract kind installed_fixed_state;
  }.
  Arguments installed_fixed_source_path {kind} _.
  Arguments installed_fixed_state {kind} _.
  Arguments installed_fixed_source_precondition {kind} _.
  Arguments installed_fixed_direct_contract {kind} _.
  Theorem source_fixed_precondition_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_source_precondition kind (installed_fixed_state input).
  Proof. intros kind input; exact (installed_fixed_source_precondition input). Qed.
  Theorem source_fixed_runtime_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_direct_contract kind (installed_fixed_state input).
  Proof. intros kind input; exact (installed_fixed_direct_contract input). Qed.
End CallFixedPurposeOneArgConstructionExtracted__artifact_6c6dc6ddb3310e50445c.
Print Assumptions
  CallFixedPurposeOneArgConstructionExtracted__artifact_6c6dc6ddb3310e50445c.source_fixed_runtime_sound.
