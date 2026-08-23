From Stdlib Require Import String.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_aa6872e0b2c60427c62a.
  Import CPythonSubscript.

  Definition mutation_identity : string := "aa6872e0b2c60427c62adfd82d1f4b16c3209b3b3cce6d6aa617485ba64dad9c".
  Definition profile_projected_mutated_guard : State -> bool :=
    guard_subscript KListInt.
  Definition profile_projected_mutated_specialized : State -> Outcome :=
    specialized_subscript KListInt.

  Theorem safe_relaxation : forall s,
    profile_projected_mutated_guard s = true ->
    contextual_refinement
      (profile_projected_mutated_specialized s)
      (generic_binary_subscr s).
  Proof. exact (subscript_refinement KListInt). Qed.
End GuardMutation_aa6872e0b2c60427c62a.

Print Assumptions GuardMutation_aa6872e0b2c60427c62a.safe_relaxation.
