From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_e6bdac61bbb47baf21bb.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "e6bdac61bbb47baf21bb7f6439b7c18067e99fc8cffc92306df39dcb2fdccf0f".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorO input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorO input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorO). Qed.
End GuardMutation_e6bdac61bbb47baf21bb.

Print Assumptions GuardMutation_e6bdac61bbb47baf21bb.safe_relaxation.
