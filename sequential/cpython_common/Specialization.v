From Stdlib Require Import Bool.

(** Opcode-independent statement of conditional specialization refinement.
    An opcode backend supplies only the three semantic obligations extracted
    from its CPython rule; the dispatch theorem is shared by every opcode. *)
Module CPythonSpecialization.
  Record Semantics : Type := {
    State : Type;
    Outcome : Type;
    guard : State -> bool;
    fast_path_precondition : State -> Prop;
    specialized : State -> Outcome;
    generic : State -> Outcome;
    deopt : State -> State;
    contextual_refinement : Outcome -> Outcome -> Prop;
  }.

  Arguments State _ : clear implicits.
  Arguments Outcome _ : clear implicits.

  Record ProofObligations (semantics : Semantics) : Prop := {
    guard_sufficient :
      forall s,
        guard semantics s = true ->
        fast_path_precondition semantics s;
    guarded_refinement :
      forall s,
        guard semantics s = true ->
        contextual_refinement semantics
          (specialized semantics s)
          (generic semantics s);
    deopt_preservation :
      forall s,
        guard semantics s = false ->
        contextual_refinement semantics
          (generic semantics (deopt semantics s))
          (generic semantics s);
  }.

  Definition dispatch (semantics : Semantics) (s : State semantics)
      : Outcome semantics :=
    if guard semantics s
    then specialized semantics s
    else generic semantics (deopt semantics s).

  Theorem conditional_contextual_refinement :
    forall semantics,
      ProofObligations semantics ->
      forall s,
        contextual_refinement semantics
          (dispatch semantics s)
          (generic semantics s).
  Proof.
    intros semantics obligations s.
    unfold dispatch.
    destruct (guard semantics s) eqn:Hguard.
    - apply (guarded_refinement semantics obligations s Hguard).
    - apply (deopt_preservation semantics obligations s Hguard).
  Qed.
End CPythonSpecialization.

Print Assumptions CPythonSpecialization.conditional_contextual_refinement.
