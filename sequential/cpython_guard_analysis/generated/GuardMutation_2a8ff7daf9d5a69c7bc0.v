From Stdlib Require Import String.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_2a8ff7daf9d5a69c7bc0.
  Import CPythonSubscript.

  Definition mutation_identity : string := "2a8ff7daf9d5a69c7bc05d8adb86fabb13f34c221fa74fa39263bc3fa27df851".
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
End GuardMutation_2a8ff7daf9d5a69c7bc0.

Print Assumptions GuardMutation_2a8ff7daf9d5a69c7bc0.safe_relaxation.
