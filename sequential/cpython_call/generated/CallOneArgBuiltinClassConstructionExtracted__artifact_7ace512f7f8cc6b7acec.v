(** Generated from one source-isolated CPython CALL capability.
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallPyExactArgs CallOneArg.

Import ListNotations.
Open Scope string_scope.

Module CallOneArgBuiltinClassConstructionExtracted__artifact_7ace512f7f8cc6b7acec.
  Import CPythonCallPyExactArgs CPythonCallOneArg.

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".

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
End CallOneArgBuiltinClassConstructionExtracted__artifact_7ace512f7f8cc6b7acec.
Print Assumptions
  CallOneArgBuiltinClassConstructionExtracted__artifact_7ace512f7f8cc6b7acec.source_one_arg_runtime_sound.
