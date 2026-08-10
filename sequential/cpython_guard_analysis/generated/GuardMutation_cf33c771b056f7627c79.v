From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_cf33c771b056f7627c79.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "cf33c771b056f7627c79e08b18fd47ce0b828fe6387dd5f7bf83df011da72e04".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorFastWithKeywords input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorFastWithKeywords input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorFastWithKeywords). Qed.
End GuardMutation_cf33c771b056f7627c79.

Print Assumptions GuardMutation_cf33c771b056f7627c79.safe_relaxation.
