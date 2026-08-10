(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (998b89020456db591be41e6529b04f4bc8c8181f).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallMethodDescriptor.

Import ListNotations.
Open Scope string_scope.

Module CallMethodDescriptorConstructionExtracted__artifact_c15b9d4b288633d58e1e.
  Import CPythonCallMethodDescriptor.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "998b89020456db591be41e6529b04f4bc8c8181f".

  Inductive MethodDescriptorInstallationRoute : Type :=
  | MethodDescriptorFastRoute | MethodDescriptorFastWithKeywordsRoute
  | MethodDescriptorNoArgsRoute | MethodDescriptorOneArgRoute.
  Record SuccessfulMethodDescriptorSourcePath : Type := {
    source_method_descriptor_route : MethodDescriptorInstallationRoute;
  }.
  Record MethodDescriptorInstalledInput : Type := {
    installed_method_descriptor_source_path :
      SuccessfulMethodDescriptorSourcePath;
    installed_method_descriptor_state : MethodDescriptorState;
    installed_method_descriptor_direct_contract :
      method_descriptor_direct_contract installed_method_descriptor_state;
  }.
  Theorem source_method_descriptor_runtime_sound :
    forall input,
      method_descriptor_direct_contract
        (installed_method_descriptor_state input).
  Proof.
    intros input; exact (installed_method_descriptor_direct_contract input).
  Qed.
End CallMethodDescriptorConstructionExtracted__artifact_c15b9d4b288633d58e1e.
Print Assumptions
  CallMethodDescriptorConstructionExtracted__artifact_c15b9d4b288633d58e1e.source_method_descriptor_runtime_sound.
