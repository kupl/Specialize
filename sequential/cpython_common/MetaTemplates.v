From Stdlib Require Import Bool.

(** Family-neutral proof bodies used by the four semantic meta-templates.
    Concrete CPython backends provide the records below; none of the theorems
    dispatches on an opcode or helper name. *)

Module PureGuardedOperation.
  Record Semantics : Type := {
    State : Type;
    Outcome : Type;
    guard : State -> bool;
    fast : State -> Outcome;
    generic : State -> Outcome;
    deopt : State -> State;
    refines : Outcome -> Outcome -> Prop;
  }.
  Arguments State _ : clear implicits.
  Arguments Outcome _ : clear implicits.

  Record Obligations (sem : Semantics) : Prop := {
    guard_establishes_domain : forall s, guard sem s = true -> True;
    fast_agrees : forall s, guard sem s = true ->
      refines sem (fast sem s) (generic sem s);
    deopt_preserves : forall s, guard sem s = false ->
      refines sem (generic sem (deopt sem s)) (generic sem s);
  }.

  Definition dispatch (sem : Semantics) (s : State sem) : Outcome sem :=
    if guard sem s then fast sem s else generic sem (deopt sem s).

  Theorem conditional_refinement : forall sem,
    Obligations sem -> forall s,
    refines sem (dispatch sem s) (generic sem s).
  Proof.
    intros sem obligations s. unfold dispatch.
    destruct (guard sem s) eqn:Hguard.
    - exact (fast_agrees sem obligations s Hguard).
    - exact (deopt_preserves sem obligations s Hguard).
  Qed.
End PureGuardedOperation.

Module VersionedCacheSpecialization.
  Record Semantics : Type := {
    State : Type;
    Cache : Type;
    Outcome : Type;
    install : State -> Cache;
    invariant : State -> Cache -> Prop;
    mutate_state : State -> State;
    mutate_cache : Cache -> Cache;
    invalidated : State -> Cache -> Prop;
    valid_guard : State -> Cache -> bool;
    cached : State -> Cache -> Outcome;
    generic : State -> Outcome;
    deopt : State -> State;
    refines : Outcome -> Outcome -> Prop;
  }.
  Arguments State _ : clear implicits.
  Arguments Cache _ : clear implicits.
  Arguments Outcome _ : clear implicits.

  Record Obligations (sem : Semantics) : Prop := {
    installer_establishes_invariant : forall s,
      invariant sem s (install sem s);
    mutation_preserves_or_invalidates : forall s c,
      invariant sem s c ->
      invariant sem (mutate_state sem s) (mutate_cache sem c) \/
      invalidated sem (mutate_state sem s) (mutate_cache sem c);
    guard_observes_invariant : forall s c,
      valid_guard sem s c = true -> invariant sem s c;
    cached_access_agrees : forall s c,
      invariant sem s c ->
      refines sem (cached sem s c) (generic sem s);
    deopt_preserves : forall s c,
      valid_guard sem s c = false ->
      refines sem (generic sem (deopt sem s)) (generic sem s);
  }.

  Definition dispatch (sem : Semantics) (s : State sem) (c : Cache sem)
      : Outcome sem :=
    if valid_guard sem s c then cached sem s c
    else generic sem (deopt sem s).

  Theorem conditional_refinement : forall sem,
    Obligations sem -> forall s c,
    refines sem (dispatch sem s c) (generic sem s).
  Proof.
    intros sem obligations s c. unfold dispatch.
    destruct (valid_guard sem s c) eqn:Hguard.
    - apply (cached_access_agrees sem obligations).
      exact (guard_observes_invariant sem obligations s c Hguard).
    - exact (deopt_preserves sem obligations s c Hguard).
  Qed.
End VersionedCacheSpecialization.

Module FrameEntrySpecialization.
  Record Semantics : Type := {
    State : Type;
    Observation : Type;
    guard : State -> bool;
    binding_agrees : State -> Prop;
    version_stable : State -> Prop;
    safety_checks_covered : State -> Prop;
    direct_frame_entry : State -> Observation;
    generic_call : State -> Observation;
    deopt : State -> State;
    refines : Observation -> Observation -> Prop;
  }.
  Arguments State _ : clear implicits.
  Arguments Observation _ : clear implicits.

  Record Obligations (sem : Semantics) : Prop := {
    guard_establishes_frame_preconditions : forall s,
      guard sem s = true ->
      binding_agrees sem s /\ version_stable sem s /\
      safety_checks_covered sem s;
    direct_entry_agrees : forall s,
      binding_agrees sem s -> version_stable sem s ->
      safety_checks_covered sem s ->
      refines sem (direct_frame_entry sem s) (generic_call sem s);
    deopt_preserves : forall s,
      guard sem s = false ->
      refines sem (generic_call sem (deopt sem s)) (generic_call sem s);
  }.

  Definition dispatch (sem : Semantics) (s : State sem) : Observation sem :=
    if guard sem s then direct_frame_entry sem s
    else generic_call sem (deopt sem s).

  Theorem conditional_refinement : forall sem,
    Obligations sem -> forall s,
    refines sem (dispatch sem s) (generic_call sem s).
  Proof.
    intros sem obligations s. unfold dispatch.
    destruct (guard sem s) eqn:Hguard.
    - destruct (guard_establishes_frame_preconditions sem obligations s Hguard)
        as [Hbinding [Hversion Hsafety]].
      exact (direct_entry_agrees sem obligations s Hbinding Hversion Hsafety).
    - exact (deopt_preserves sem obligations s Hguard).
  Qed.
End FrameEntrySpecialization.

Module OrderedTaggedProtocolDispatch.
  Record Semantics : Type := {
    State : Type;
    Outcome : Type;
    select_fast_branch : State -> bool;
    selector_order_agrees : State -> Prop;
    marker_selects_same_branch : State -> Prop;
    fast_branch : State -> Outcome;
    generic_dispatch : State -> Outcome;
    deopt : State -> State;
    refines : Outcome -> Outcome -> Prop;
  }.
  Arguments State _ : clear implicits.
  Arguments Outcome _ : clear implicits.

  Record Obligations (sem : Semantics) : Prop := {
    selected_branch_agrees : forall s,
      select_fast_branch sem s = true ->
      selector_order_agrees sem s -> marker_selects_same_branch sem s ->
      refines sem (fast_branch sem s) (generic_dispatch sem s);
    selector_and_marker_valid : forall s,
      select_fast_branch sem s = true ->
      selector_order_agrees sem s /\ marker_selects_same_branch sem s;
    deopt_preserves : forall s,
      select_fast_branch sem s = false ->
      refines sem (generic_dispatch sem (deopt sem s))
                  (generic_dispatch sem s);
  }.

  Definition dispatch (sem : Semantics) (s : State sem) : Outcome sem :=
    if select_fast_branch sem s then fast_branch sem s
    else generic_dispatch sem (deopt sem s).

  Theorem conditional_refinement : forall sem,
    Obligations sem -> forall s,
    refines sem (dispatch sem s) (generic_dispatch sem s).
  Proof.
    intros sem obligations s. unfold dispatch.
    destruct (select_fast_branch sem s) eqn:Hselector.
    - destruct (selector_and_marker_valid sem obligations s Hselector)
        as [Horder Hmarker].
      exact (selected_branch_agrees sem obligations s Hselector Horder Hmarker).
    - exact (deopt_preserves sem obligations s Hselector).
  Qed.
End OrderedTaggedProtocolDispatch.

Print Assumptions PureGuardedOperation.conditional_refinement.
Print Assumptions VersionedCacheSpecialization.conditional_refinement.
Print Assumptions FrameEntrySpecialization.conditional_refinement.
Print Assumptions OrderedTaggedProtocolDispatch.conditional_refinement.
