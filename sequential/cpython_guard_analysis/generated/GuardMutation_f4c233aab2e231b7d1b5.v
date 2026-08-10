From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_f4c233aab2e231b7d1b5.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "f4c233aab2e231b7d1b533d7725370c35ca4b44d9cae8f1d2bb59dfa45b383bc".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorFast input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorFast input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorFast). Qed.
End GuardMutation_f4c233aab2e231b7d1b5.

Print Assumptions GuardMutation_f4c233aab2e231b7d1b5.safe_relaxation.
