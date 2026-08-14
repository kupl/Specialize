(** Opcode-independent lifting from one observable counterexample to a
    contextual-refinement refutation.  Source adapters provide the witness;
    this theorem contains no CPython opcode, family, uop, or helper names. *)
Module GoalDirectedRefutation.
  Theorem observation_difference :
    forall (State Observation : Type)
      (specialized generic : State -> Observation)
      (refines : Observation -> Observation -> Prop),
      (exists s, ~ refines (specialized s) (generic s)) ->
      ~ (forall s, refines (specialized s) (generic s)).
  Proof.
    intros State Observation specialized generic refines
      [s Hdifference] Hall.
    exact (Hdifference (Hall s)).
  Qed.
End GoalDirectedRefutation.

Print Assumptions GoalDirectedRefutation.observation_difference.
