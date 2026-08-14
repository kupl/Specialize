From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral CallPurpose.

Open Scope string_scope.

Module GuardMutation_2ee53e6b8296efdc0619.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral CPythonCallPurpose.

  Definition mutation_identity : string := "2ee53e6b8296efdc0619ffa215a685d876ff80dff57f2c27cbfbc6a84f71ba3d".

  Theorem safe_relaxation : forall input,
    list_append_subtype_contract input ->
    guard_list_append_subtype input = true ->
    contextual_refinement
      (specialized_list_append_subtype input)
      (generic_purpose_call CallListAppend
        (list_append_purpose_input input)).
  Proof. exact list_append_subtype_refinement. Qed.
End GuardMutation_2ee53e6b8296efdc0619.

Print Assumptions GuardMutation_2ee53e6b8296efdc0619.safe_relaxation.
