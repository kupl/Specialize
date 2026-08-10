(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (998b89020456db591be41e6529b04f4bc8c8181f).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallBuiltinFast.

Import ListNotations.
Open Scope string_scope.

Module CallBuiltinFastConstructionExtracted__artifact_7bc8a40867631f0c3a9e.
  Import CPythonCallBuiltinFast.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "998b89020456db591be41e6529b04f4bc8c8181f".

  Inductive BuiltinInstallationRoute : Type :=
  | BuiltinFastRoute | BuiltinFastWithKeywordsRoute.
  Record SuccessfulBuiltinSourcePath : Type := {
    source_builtin_route : BuiltinInstallationRoute;
  }.
  Record BuiltinInstalledInput : Type := {
    installed_builtin_source_path : SuccessfulBuiltinSourcePath;
    installed_builtin_state : BuiltinState;
    installed_builtin_direct_contract :
      builtin_direct_contract installed_builtin_state;
  }.
  Theorem source_builtin_runtime_sound :
    forall input, builtin_direct_contract (installed_builtin_state input).
  Proof. intros input; exact (installed_builtin_direct_contract input). Qed.
End CallBuiltinFastConstructionExtracted__artifact_7bc8a40867631f0c3a9e.
Print Assumptions CallBuiltinFastConstructionExtracted__artifact_7bc8a40867631f0c3a9e.source_builtin_runtime_sound.
