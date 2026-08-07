(** Generated from one source-isolated CPython CALL capability.
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallMethodDescriptor.

Import ListNotations.
Open Scope string_scope.

Module CallMethodDescriptorConstructionExtracted__artifact_c96aac38746310f0e1ef.
  Import CPythonCallMethodDescriptor.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".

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
End CallMethodDescriptorConstructionExtracted__artifact_c96aac38746310f0e1ef.
Print Assumptions
  CallMethodDescriptorConstructionExtracted__artifact_c96aac38746310f0e1ef.source_method_descriptor_runtime_sound.
