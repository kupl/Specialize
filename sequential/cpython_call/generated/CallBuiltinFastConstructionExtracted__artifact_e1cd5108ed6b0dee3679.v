(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Do not edit. *)
From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallBuiltinFast.

Import ListNotations.
Open Scope string_scope.

Module CallBuiltinFastConstructionExtracted__artifact_e1cd5108ed6b0dee3679.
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
    installed_builtin_observable_boundary :
      builtin_observable_boundary installed_builtin_state;
  }.
  Theorem source_builtin_observable_boundary :
    forall input, builtin_observable_boundary (installed_builtin_state input).
  Proof.
    intros input; exact (installed_builtin_observable_boundary input).
  Qed.
End CallBuiltinFastConstructionExtracted__artifact_e1cd5108ed6b0dee3679.
Print Assumptions
  CallBuiltinFastConstructionExtracted__artifact_e1cd5108ed6b0dee3679.source_builtin_observable_boundary.
