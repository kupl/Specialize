From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_82cb9db3d4a437aaa230.
  Import CPythonSubscript.

  Definition mutation_identity : string := "82cb9db3d4a437aaa230aa471e728b19497e96a39b981a4642c48b8977ea6ea1".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_82cb9db3d4a437aaa230.

Print Assumptions GuardMutation_82cb9db3d4a437aaa230.safe_relaxation.
