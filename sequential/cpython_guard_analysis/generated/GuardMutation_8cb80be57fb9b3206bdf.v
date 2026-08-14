From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_8cb80be57fb9b3206bdf.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "8cb80be57fb9b3206bdfd3f13df608205839b4499c03be83d8b658e51fa3656d".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorFastWithKeywords input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorFastWithKeywords input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorFastWithKeywords). Qed.
End GuardMutation_8cb80be57fb9b3206bdf.

Print Assumptions GuardMutation_8cb80be57fb9b3206bdf.safe_relaxation.
