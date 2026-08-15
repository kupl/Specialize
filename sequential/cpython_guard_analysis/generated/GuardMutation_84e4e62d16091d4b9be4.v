From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_84e4e62d16091d4b9be4.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "84e4e62d16091d4b9be4b8efbb5415ee413c9355a4717d0604a3915dea7b7af4".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorFastWithKeywords input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorFastWithKeywords input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorFastWithKeywords). Qed.
End GuardMutation_84e4e62d16091d4b9be4.

Print Assumptions GuardMutation_84e4e62d16091d4b9be4.safe_relaxation.
