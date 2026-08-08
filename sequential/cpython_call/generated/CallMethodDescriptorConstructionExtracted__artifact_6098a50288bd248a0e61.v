(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (1d90627f1660253b30e5efc2ca092a6231737993).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallMethodDescriptor.

Import ListNotations.
Open Scope string_scope.

Module CallMethodDescriptorConstructionExtracted__artifact_6098a50288bd248a0e61.
  Import CPythonCallMethodDescriptor.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "1d90627f1660253b30e5efc2ca092a6231737993".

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
End CallMethodDescriptorConstructionExtracted__artifact_6098a50288bd248a0e61.
Print Assumptions
  CallMethodDescriptorConstructionExtracted__artifact_6098a50288bd248a0e61.source_method_descriptor_runtime_sound.
