From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallMethodDescriptor.

Open Scope string_scope.

Module GuardMutation_bae97201ad538f6019b0.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral
    CPythonCallMethodDescriptor.

  Definition mutation_identity : string := "bae97201ad538f6019b060c3766487196fae313dc3fbfeaa81ee10dc08674135".

  Theorem safe_relaxation : forall input,
    method_descriptor_direct_contract input ->
    descriptor_receiver_subtype_guard MethodDescriptorO input = true ->
    contextual_refinement
      (specialized_method_descriptor_receiver_subtype
        MethodDescriptorO input)
      (generic_method_descriptor_call input).
  Proof. exact (descriptor_receiver_subtype_refinement MethodDescriptorO). Qed.
End GuardMutation_bae97201ad538f6019b0.

Print Assumptions GuardMutation_bae97201ad538f6019b0.safe_relaxation.
