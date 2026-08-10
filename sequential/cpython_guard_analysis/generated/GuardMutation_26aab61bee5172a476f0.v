From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Open Scope string_scope.

Module GuardMutation_26aab61bee5172a476f0.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "26aab61bee5172a476f0db8817985b5ed3711688011a7d371b06997949794bf6".

  Theorem safe_relaxation : forall input,
    list_append_subtype_contract input ->
    guard_list_append_subtype input = true ->
    contextual_refinement
      (specialized_list_append_subtype input)
      (generic_purpose_call CallListAppend
        (list_append_purpose_input input)).
  Proof. exact list_append_subtype_refinement. Qed.
End GuardMutation_26aab61bee5172a476f0.

Print Assumptions GuardMutation_26aab61bee5172a476f0.safe_relaxation.
