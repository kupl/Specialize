(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (998b89020456db591be41e6529b04f4bc8c8181f).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallNonPyGeneral.

Import ListNotations.
Open Scope string_scope.

Module CallNonPythonGeneralConstructionExtracted__artifact_0ba0ba35d8d31a878948.
  Import CPythonCallNonPyGeneral.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "998b89020456db591be41e6529b04f4bc8c8181f".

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
End CallNonPythonGeneralConstructionExtracted__artifact_0ba0ba35d8d31a878948.
Print Assumptions
  CallNonPythonGeneralConstructionExtracted__artifact_0ba0ba35d8d31a878948.source_non_py_runtime_sound.
