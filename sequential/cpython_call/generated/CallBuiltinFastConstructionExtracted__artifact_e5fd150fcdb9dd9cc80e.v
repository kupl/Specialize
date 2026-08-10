(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (8ed1479619a3487af72a7c44bf61c9711370d4da).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallBuiltinFast.

Import ListNotations.
Open Scope string_scope.

Module CallBuiltinFastConstructionExtracted__artifact_e5fd150fcdb9dd9cc80e.
  Import CPythonCallBuiltinFast.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "8ed1479619a3487af72a7c44bf61c9711370d4da".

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
End CallBuiltinFastConstructionExtracted__artifact_e5fd150fcdb9dd9cc80e.
Print Assumptions CallBuiltinFastConstructionExtracted__artifact_e5fd150fcdb9dd9cc80e.source_builtin_runtime_sound.
