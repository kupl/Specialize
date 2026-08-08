From Stdlib Require Import Bool.

(** Opcode- and value-model-independent interface used by specialization
    soundness templates.  Concrete CPython families choose their own state,
    outcome, observation, and observation relation; the core only states the
    conditional refinement protocol. *)
Module TemplateCore.
  Record ObservationInterface : Type := {
    State : Type;
    Outcome : Type;
    Observation : Type;
    observes : Outcome -> Observation -> Prop;
  }.

  Arguments State _ : clear implicits.
  Arguments Outcome _ : clear implicits.
  Arguments Observation _ : clear implicits.

  Definition contextual_refinement (interface : ObservationInterface)
      (implementation specification : Outcome interface) : Prop :=
    forall observation,
      observes interface implementation observation ->
      observes interface specification observation.

  Lemma contextual_refinement_refl :
    forall interface (outcome : Outcome interface),
      contextual_refinement interface outcome outcome.
  Proof. intros interface outcome observation Hobs. exact Hobs. Qed.

  Lemma contextual_refinement_trans :
    forall interface (first second third : Outcome interface),
      contextual_refinement interface first second ->
      contextual_refinement interface second third ->
      contextual_refinement interface first third.
  Proof.
    intros interface first second third Hfirst Hsecond observation Hobs.
    apply Hsecond, Hfirst, Hobs.
  Qed.

  Record Semantics (interface : ObservationInterface) : Type := {
    guard : State interface -> bool;
    fast_path_precondition : State interface -> Prop;
    specialized : State interface -> Outcome interface;
    generic : State interface -> Outcome interface;
    deopt : State interface -> State interface;
  }.

  Record ProofObligations
      (interface : ObservationInterface)
      (semantics : Semantics interface) : Prop := {
    guard_sufficient :
      forall state,
        guard interface semantics state = true ->
        fast_path_precondition interface semantics state;
    guarded_refinement :
      forall state,
        guard interface semantics state = true ->
        contextual_refinement interface
          (specialized interface semantics state)
          (generic interface semantics state);
    deopt_preservation :
      forall state,
        guard interface semantics state = false ->
        contextual_refinement interface
          (generic interface semantics (deopt interface semantics state))
          (generic interface semantics state);
  }.

  Definition dispatch
      (interface : ObservationInterface)
      (semantics : Semantics interface)
      (state : State interface) : Outcome interface :=
    if guard interface semantics state
    then specialized interface semantics state
    else generic interface semantics (deopt interface semantics state).

  Theorem conditional_contextual_refinement :
    forall interface semantics,
      ProofObligations interface semantics ->
      forall state,
        contextual_refinement interface
          (dispatch interface semantics state)
          (generic interface semantics state).
  Proof.
    intros interface semantics obligations state.
    unfold dispatch.
    destruct (guard interface semantics state) eqn:Hguard.
    - apply (guarded_refinement interface semantics obligations state Hguard).
    - apply (deopt_preservation interface semantics obligations state Hguard).
  Qed.
End TemplateCore.

Print Assumptions TemplateCore.contextual_refinement_refl.
Print Assumptions TemplateCore.contextual_refinement_trans.
Print Assumptions TemplateCore.conditional_contextual_refinement.
