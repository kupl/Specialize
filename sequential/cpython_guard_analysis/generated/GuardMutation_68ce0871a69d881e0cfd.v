From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Open Scope string_scope.

Module GuardMutation_68ce0871a69d881e0cfd.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "68ce0871a69d881e0cfdf5a858aadb645c06a398c9be78efada253bf1109339c".

  Theorem safe_relaxation : forall input,
    list_append_subtype_contract input ->
    guard_list_append_subtype input = true ->
    contextual_refinement
      (specialized_list_append_subtype input)
      (generic_purpose_call CallListAppend
        (list_append_purpose_input input)).
  Proof. exact list_append_subtype_refinement. Qed.
End GuardMutation_68ce0871a69d881e0cfd.

Print Assumptions GuardMutation_68ce0871a69d881e0cfd.safe_relaxation.
