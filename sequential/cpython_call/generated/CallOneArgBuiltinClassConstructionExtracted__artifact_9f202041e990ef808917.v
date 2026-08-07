(** Generated from one source-isolated CPython CALL capability.
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallPyExactArgs CallOneArg.

Import ListNotations.
Open Scope string_scope.

Module CallOneArgBuiltinClassConstructionExtracted__artifact_9f202041e990ef808917.
  Import CPythonCallPyExactArgs CPythonCallOneArg.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".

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
End CallOneArgBuiltinClassConstructionExtracted__artifact_9f202041e990ef808917.
Print Assumptions
  CallOneArgBuiltinClassConstructionExtracted__artifact_9f202041e990ef808917.source_one_arg_runtime_sound.
