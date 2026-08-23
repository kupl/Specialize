(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallBuiltinFast.

Import ListNotations.
Open Scope string_scope.

Module CallBuiltinFastConstructionExtracted__artifact_4c89145c7d0a1fb4a0c4.
  Import CPythonCallBuiltinFast.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".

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
End CallBuiltinFastConstructionExtracted__artifact_4c89145c7d0a1fb4a0c4.
Print Assumptions CallBuiltinFastConstructionExtracted__artifact_4c89145c7d0a1fb4a0c4.source_builtin_runtime_sound.
