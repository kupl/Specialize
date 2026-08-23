From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_357a1230696509c3abbe.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "357a1230696509c3abbe0cba18e8cab7bcac106f200bc8ec68d7c13bad3e35f1".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorFastWithKeywords input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorFastWithKeywords input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorFastWithKeywords). Qed.
End GuardMutation_357a1230696509c3abbe.

Print Assumptions GuardMutation_357a1230696509c3abbe.safe_relaxation.
