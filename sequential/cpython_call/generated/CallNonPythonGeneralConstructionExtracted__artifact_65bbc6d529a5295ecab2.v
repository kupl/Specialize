(** Generated from one source-isolated CPython CALL capability.
    3.14.6+ (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallNonPyGeneral.

Import ListNotations.
Open Scope string_scope.

Module CallNonPythonGeneralConstructionExtracted__artifact_65bbc6d529a5295ecab2.
  Import CPythonCallNonPyGeneral.

  Definition source_version : string := "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".

  Inductive NonPyInstallationRoute : Type :=
  | ClassFallback | MethodDescriptorFallback
  | CFunctionFallback | DispatcherFallback.

  Record SuccessfulNonPySourcePath : Type := {
    source_non_py_route : NonPyInstallationRoute;
  }.
  Record NonPyInstalledInput : Type := {
    installed_non_py_source_path : SuccessfulNonPySourcePath;
    installed_non_py_state : NonPyState;
    installed_non_py_vectorcall_contract :
      external_vectorcall_contract installed_non_py_state;
  }.
  Theorem source_non_py_runtime_sound :
    forall input, external_vectorcall_contract (installed_non_py_state input).
  Proof. intros input; exact (installed_non_py_vectorcall_contract input). Qed.
End CallNonPythonGeneralConstructionExtracted__artifact_65bbc6d529a5295ecab2.
Print Assumptions
  CallNonPythonGeneralConstructionExtracted__artifact_65bbc6d529a5295ecab2.source_non_py_runtime_sound.
