From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_290c1c8018f91d86e64e.
  Import CPythonSubscript.

  Definition mutation_identity : string := "290c1c8018f91d86e64e87dd5d95fcfaa498bdcbad4d9db4983e360e75b2a483".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_290c1c8018f91d86e64e.

Print Assumptions GuardMutation_290c1c8018f91d86e64e.safe_relaxation.
