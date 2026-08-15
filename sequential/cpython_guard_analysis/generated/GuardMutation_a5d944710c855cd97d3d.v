From Stdlib Require Import String.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_a5d944710c855cd97d3d.
  Import CPythonSubscript.

  Definition mutation_identity : string := "a5d944710c855cd97d3d5ea7f283a02838c448ee665e9be757ff080db8acf846".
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
End GuardMutation_a5d944710c855cd97d3d.

Print Assumptions GuardMutation_a5d944710c855cd97d3d.safe_relaxation.
