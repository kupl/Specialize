From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Open Scope string_scope.

Module GuardMutation_eb1abbeec5fa75ccb510.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "eb1abbeec5fa75ccb51068ef67c610f00ab3a169f2a7f8326144efd506890b09".

  Theorem safe_relaxation : forall input,
    list_append_subtype_contract input ->
    guard_list_append_subtype input = true ->
    contextual_refinement
      (specialized_list_append_subtype input)
      (generic_purpose_call CallListAppend
        (list_append_purpose_input input)).
  Proof. exact list_append_subtype_refinement. Qed.
End GuardMutation_eb1abbeec5fa75ccb510.

Print Assumptions GuardMutation_eb1abbeec5fa75ccb510.safe_relaxation.
