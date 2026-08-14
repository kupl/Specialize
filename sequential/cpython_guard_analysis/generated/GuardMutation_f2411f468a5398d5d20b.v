From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_f2411f468a5398d5d20b.
  Import CPythonSubscript.

  Definition mutation_identity : string := "f2411f468a5398d5d20b13bab4ab00ef04d889bab25de613ac6b5dd38b6dbbde".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_f2411f468a5398d5d20b.

Print Assumptions GuardMutation_f2411f468a5398d5d20b.safe_relaxation.
