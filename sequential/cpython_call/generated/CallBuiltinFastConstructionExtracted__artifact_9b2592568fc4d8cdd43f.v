(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (1d90627f1660253b30e5efc2ca092a6231737993).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallBuiltinFast.

Import ListNotations.
Open Scope string_scope.

Module CallBuiltinFastConstructionExtracted__artifact_9b2592568fc4d8cdd43f.
  Import CPythonCallBuiltinFast.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "1d90627f1660253b30e5efc2ca092a6231737993".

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
End CallBuiltinFastConstructionExtracted__artifact_9b2592568fc4d8cdd43f.
Print Assumptions CallBuiltinFastConstructionExtracted__artifact_9b2592568fc4d8cdd43f.source_builtin_runtime_sound.
