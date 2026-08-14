From Stdlib Require Import String.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_2f3dea4d396183b4bf80.
  Import CPythonSubscript.

  Definition mutation_identity : string := "2f3dea4d396183b4bf80356ea2028754b2055d3f2d5d244d435000d74749a865".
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
End GuardMutation_2f3dea4d396183b4bf80.

Print Assumptions GuardMutation_2f3dea4d396183b4bf80.safe_relaxation.
