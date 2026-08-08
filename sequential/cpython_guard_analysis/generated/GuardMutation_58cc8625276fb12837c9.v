From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_58cc8625276fb12837c9.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "58cc8625276fb12837c978091805e31a5e12ab31b618458564c9a8d40912aeb1".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorFastWithKeywords input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorFastWithKeywords input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorFastWithKeywords). Qed.
End GuardMutation_58cc8625276fb12837c9.

Print Assumptions GuardMutation_58cc8625276fb12837c9.safe_relaxation.
