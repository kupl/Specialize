From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_b30f4f0c907f53d25d64.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "b30f4f0c907f53d25d64ca49f90c295bc181e2407f936bcff577bfcd09200553".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorNoArgs input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorNoArgs input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorNoArgs). Qed.
End GuardMutation_b30f4f0c907f53d25d64.

Print Assumptions GuardMutation_b30f4f0c907f53d25d64.safe_relaxation.
