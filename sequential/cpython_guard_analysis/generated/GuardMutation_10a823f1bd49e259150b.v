From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_10a823f1bd49e259150b.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "10a823f1bd49e259150b52466c58e0286a673e68bd1ca8e6e6cd6e333fa55d03".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorNoArgs input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorNoArgs input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorNoArgs). Qed.
End GuardMutation_10a823f1bd49e259150b.

Print Assumptions GuardMutation_10a823f1bd49e259150b.safe_relaxation.
