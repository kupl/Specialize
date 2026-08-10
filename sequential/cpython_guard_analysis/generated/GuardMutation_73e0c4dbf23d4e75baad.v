From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Open Scope string_scope.

Module GuardMutation_73e0c4dbf23d4e75baad.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "73e0c4dbf23d4e75baadf22c450aeea463c47eb822fb35aac586d194f15f72b4".

  Theorem safe_relaxation : forall input,
    list_append_subtype_contract input ->
    guard_list_append_subtype input = true ->
    contextual_refinement
      (specialized_list_append_subtype input)
      (generic_purpose_call CallListAppend
        (list_append_purpose_input input)).
  Proof. exact list_append_subtype_refinement. Qed.
End GuardMutation_73e0c4dbf23d4e75baad.

Print Assumptions GuardMutation_73e0c4dbf23d4e75baad.safe_relaxation.
