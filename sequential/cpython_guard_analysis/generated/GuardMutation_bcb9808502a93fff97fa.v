From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_bcb9808502a93fff97fa.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "bcb9808502a93fff97faa86afb7bd850e5d9f80d557636106036d633de84d3af".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorNoArgs input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorNoArgs input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorNoArgs). Qed.
End GuardMutation_bcb9808502a93fff97fa.

Print Assumptions GuardMutation_bcb9808502a93fff97fa.safe_relaxation.
