(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Do not edit. *)
From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallOneArg.

Import ListNotations.
Open Scope string_scope.

Module CallOneArgBuiltinClassConstructionExtracted.
  Import CPythonCallPyExactArgs CPythonCallOneArg.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".

  Inductive SuccessfulOneArgSourcePath : OneArgKind -> Type :=
  | TypeOneSourcePath : SuccessfulOneArgSourcePath CallTypeOne
  | StrOneSourcePath : SuccessfulOneArgSourcePath CallStrOne
  | TupleOneSourcePath : SuccessfulOneArgSourcePath CallTupleOne.
  Record OneArgInstalledInput (kind : OneArgKind) : Type := {
    installed_one_arg_source_path : SuccessfulOneArgSourcePath kind;
    installed_one_arg_state : OneArgState;
    installed_one_arg_arity :
      oparg (one_arg_machine_state installed_one_arg_state) = 1;
    installed_one_arg_direct_contract :
      one_arg_direct_contract kind installed_one_arg_state;
  }.
  Arguments installed_one_arg_source_path {kind} _.
  Arguments installed_one_arg_state {kind} _.
  Arguments installed_one_arg_arity {kind} _.
  Arguments installed_one_arg_direct_contract {kind} _.
  Theorem source_one_arg_arity_sound :
    forall kind (input : OneArgInstalledInput kind),
      oparg (one_arg_machine_state (installed_one_arg_state input)) = 1.
  Proof. intros kind input; exact (installed_one_arg_arity input). Qed.
  Theorem source_one_arg_runtime_sound :
    forall kind (input : OneArgInstalledInput kind),
      one_arg_direct_contract kind (installed_one_arg_state input).
  Proof. intros kind input; exact (installed_one_arg_direct_contract input). Qed.

  (** The CompCert path does not inherit the historical whole-call equality
      above.  It carries only source-installed arity plus the observable
      result-validation/periodic boundary selected for this exact builtin. *)
  Record OneArgObservableInstalledInput (kind : OneArgKind) : Type := {
    installed_observable_one_arg_source_path :
      SuccessfulOneArgSourcePath kind;
    installed_observable_one_arg_state : OneArgState;
    installed_observable_one_arg_arity :
      oparg
        (one_arg_machine_state installed_observable_one_arg_state) = 1;
    installed_observable_one_arg_boundary :
      one_arg_observable_boundary
        kind installed_observable_one_arg_state;
  }.
  Arguments installed_observable_one_arg_source_path {kind} _.
  Arguments installed_observable_one_arg_state {kind} _.
  Arguments installed_observable_one_arg_arity {kind} _.
  Arguments installed_observable_one_arg_boundary {kind} _.
  Theorem source_observable_one_arg_arity_sound :
    forall kind (input : OneArgObservableInstalledInput kind),
      oparg
        (one_arg_machine_state
          (installed_observable_one_arg_state input)) = 1.
  Proof.
    intros kind input. exact (installed_observable_one_arg_arity input).
  Qed.
  Theorem source_one_arg_observable_boundary_sound :
    forall kind (input : OneArgObservableInstalledInput kind),
      one_arg_observable_boundary kind
        (installed_observable_one_arg_state input).
  Proof.
    intros kind input. exact (installed_observable_one_arg_boundary input).
  Qed.
End CallOneArgBuiltinClassConstructionExtracted.
Print Assumptions
  CallOneArgBuiltinClassConstructionExtracted.source_one_arg_runtime_sound.
Print Assumptions
  CallOneArgBuiltinClassConstructionExtracted.source_one_arg_observable_boundary_sound.
