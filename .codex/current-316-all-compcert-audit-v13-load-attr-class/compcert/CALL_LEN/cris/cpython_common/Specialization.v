From Stdlib Require Import Bool List.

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

(** The EffectIR planner may select any conjunction of known lower obligation
    roles (action, stack, cache, counter, frame, exception, or selector).
    The selected roles and their stage evidence are visible in the Rocq type;
    the bridge is independent of their number, order, opcode, and family. *)
Module CPythonEffectBridges.
  Import CPythonSpecialization.

  (** Lower obligations are indexed by the only middle stage they may
      contribute to.  A cache obligation therefore cannot accidentally be
      placed in the guard or deopt bundle: that is a Rocq type error. *)
  Inductive ProofStage : Type :=
  | GuardStage
  | FastStage
  | DeoptStage.

  Inductive LowerObligationKind : ProofStage -> Type :=
  | GuardEntailsActionDomain : LowerObligationKind GuardStage
  | ContractEstablishesActionDomain : LowerObligationKind GuardStage
  | SourceEstablishesActionDomain : LowerObligationKind GuardStage
  | InstallerGuardCompatibility : LowerObligationKind GuardStage
  | ActionContractCompatibility : LowerObligationKind FastStage
  | StackTransitionSafety : LowerObligationKind FastStage
  | InstallerEstablishesCacheInvariant : LowerObligationKind FastStage
  | CacheStabilityOrInvalidation : LowerObligationKind FastStage
  | CounterTransitionSafety : LowerObligationKind FastStage
  | FrameEntrySafety : LowerObligationKind FastStage
  | ExceptionObservationPreservation : LowerObligationKind FastStage
  | SelectorOrderAgreement : LowerObligationKind FastStage.

  Definition StageStatement
      (semantics : Semantics) (stage : ProofStage) : Prop :=
    match stage with
    | GuardStage =>
        forall s,
          guard semantics s = true ->
          fast_path_precondition semantics s
    | FastStage =>
        forall s,
          guard semantics s = true ->
          contextual_refinement semantics
            (specialized semantics s)
            (generic semantics s)
    | DeoptStage =>
        forall s,
          guard semantics s = false ->
          contextual_refinement semantics
            (generic semantics (deopt semantics s))
            (generic semantics s)
    end.

  (** One proof node is materialized for every selected lower obligation.
      The list is part of the type, so deleting a node while retaining the
      EffectIR-derived required list is rejected by the kernel. *)
  Fixpoint StageEvidence
      {stage : ProofStage}
      (statement : Prop)
      (required : list (LowerObligationKind stage)) : Type :=
    match required with
    | nil => unit
    | _ :: rest => (statement * StageEvidence statement rest)%type
    end.

  Fixpoint repeat_stage_evidence
      {stage : ProofStage}
      {statement : Prop}
      (required : list (LowerObligationKind stage))
      (Hstatement : statement) : StageEvidence statement required :=
    match required as items return StageEvidence statement items with
    | nil => tt
    | _ :: rest =>
        (Hstatement, repeat_stage_evidence rest Hstatement)
    end.

  Record StageCertificate
      (semantics : Semantics)
      (stage : ProofStage)
      (required : list (LowerObligationKind stage)) : Type := {
    stage_result : StageStatement semantics stage;
    stage_lower_evidence :
      StageEvidence (StageStatement semantics stage) required;
  }.

  Definition certify_stage
      {semantics : Semantics}
      {stage : ProofStage}
      (required : list (LowerObligationKind stage))
      (Hstage : StageStatement semantics stage)
      : StageCertificate semantics stage required :=
    {| stage_result := Hstage;
       stage_lower_evidence := repeat_stage_evidence required Hstage |}.

  Record TypedCapabilityBridge
      (semantics : Semantics)
      (guard_obligations : list (LowerObligationKind GuardStage))
      (fast_obligations : list (LowerObligationKind FastStage))
      (deopt_obligations : list (LowerObligationKind DeoptStage)) : Type := {
    typed_guard_certificate :
      StageCertificate semantics GuardStage guard_obligations;
    typed_fast_certificate :
      StageCertificate semantics FastStage fast_obligations;
    typed_deopt_certificate :
      StageCertificate semantics DeoptStage deopt_obligations;
  }.

  Definition typed_bridge_from_stage_obligations
      (guard_obligations : list (LowerObligationKind GuardStage))
      (fast_obligations : list (LowerObligationKind FastStage))
      (deopt_obligations : list (LowerObligationKind DeoptStage))
      {semantics : Semantics}
      (Hguard : StageStatement semantics GuardStage)
      (Hfast : StageStatement semantics FastStage)
      (Hdeopt : StageStatement semantics DeoptStage)
      : TypedCapabilityBridge semantics
          guard_obligations fast_obligations deopt_obligations :=
    {| typed_guard_certificate := certify_stage guard_obligations Hguard;
       typed_fast_certificate := certify_stage fast_obligations Hfast;
       typed_deopt_certificate := certify_stage deopt_obligations Hdeopt |}.

  Definition discharge_typed_capability_bridge
      (semantics : Semantics)
      (guard_obligations : list (LowerObligationKind GuardStage))
      (fast_obligations : list (LowerObligationKind FastStage))
      (deopt_obligations : list (LowerObligationKind DeoptStage))
      (bridge : TypedCapabilityBridge semantics
        guard_obligations fast_obligations deopt_obligations)
      : ProofObligations semantics.
  Proof.
    destruct bridge as [guard_certificate fast_certificate deopt_certificate].
    destruct guard_certificate as [Hguard Hguard_evidence].
    destruct fast_certificate as [Hfast Hfast_evidence].
    destruct deopt_certificate as [Hdeopt Hdeopt_evidence].
    constructor; assumption.
  Defined.

  Definition assemble_selected_stage_obligations
      (guard_obligations : list (LowerObligationKind GuardStage))
      (fast_obligations : list (LowerObligationKind FastStage))
      (deopt_obligations : list (LowerObligationKind DeoptStage))
      {semantics : Semantics}
      (Hguard : StageStatement semantics GuardStage)
      (Hfast : StageStatement semantics FastStage)
      (Hdeopt : StageStatement semantics DeoptStage)
      : ProofObligations semantics :=
    discharge_typed_capability_bridge semantics
      guard_obligations fast_obligations deopt_obligations
      (typed_bridge_from_stage_obligations
        guard_obligations fast_obligations deopt_obligations
        Hguard Hfast Hdeopt).

  Definition expose_selected_stage_obligations
      (guard_obligations : list (LowerObligationKind GuardStage))
      (fast_obligations : list (LowerObligationKind FastStage))
      (deopt_obligations : list (LowerObligationKind DeoptStage))
      {semantics : Semantics}
      (obligations : ProofObligations semantics)
      : ProofObligations semantics :=
    assemble_selected_stage_obligations
      guard_obligations fast_obligations deopt_obligations
      (guard_sufficient semantics obligations)
      (guarded_refinement semantics obligations)
      (deopt_preservation semantics obligations).

  Theorem typed_conditional_contextual_refinement :
    forall semantics guard_obligations fast_obligations deopt_obligations
      (bridge : TypedCapabilityBridge semantics
        guard_obligations fast_obligations deopt_obligations) s,
      contextual_refinement semantics
        (dispatch semantics s)
        (generic semantics s).
  Proof.
    intros semantics guard_obligations fast_obligations deopt_obligations
      bridge s.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact (discharge_typed_capability_bridge semantics
      guard_obligations fast_obligations deopt_obligations bridge).
  Qed.

  Record CapabilityBridge (semantics : Semantics) : Type := {
    GuardFacts : State semantics -> Prop;
    FastFacts : State semantics -> Prop;
    DeoptFacts : State semantics -> Prop;

    establish_guard_facts :
      forall s,
        guard semantics s = true ->
        GuardFacts s;
    establish_fast_facts :
      forall s,
        guard semantics s = true ->
        FastFacts s;
    establish_deopt_facts :
      forall s,
        guard semantics s = false ->
        DeoptFacts s;

    guard_sufficient_from_facts :
      forall s,
        GuardFacts s ->
        fast_path_precondition semantics s;
    guarded_refinement_from_facts :
      forall s,
        FastFacts s ->
        contextual_refinement semantics
          (specialized semantics s)
          (generic semantics s);
    deopt_preservation_from_facts :
      forall s,
        DeoptFacts s ->
        contextual_refinement semantics
          (generic semantics (deopt semantics s))
          (generic semantics s);
  }.

  Definition discharge_capability_bridge
      (semantics : Semantics)
      (bridge : CapabilityBridge semantics)
      : ProofObligations semantics.
  Proof.
    constructor.
    - intros s Hguard.
      apply (guard_sufficient_from_facts semantics bridge s).
      apply (establish_guard_facts semantics bridge s Hguard).
    - intros s Hguard.
      apply (guarded_refinement_from_facts semantics bridge s).
      apply (establish_fast_facts semantics bridge s Hguard).
    - intros s Hguard.
      apply (deopt_preservation_from_facts semantics bridge s).
      apply (establish_deopt_facts semantics bridge s Hguard).
  Defined.

  (** Compatibility constructor for renderers that already expose the three
      middle-stage proofs.  It still passes through [CapabilityBridge], so the
      renderer no longer constructs [ProofObligations] directly.  New
      renderers can instead instantiate [GuardFacts], [FastFacts], and
      [DeoptFacts] with their selected lower EffectIR obligations. *)
  Definition bridge_from_stage_obligations
      (semantics : Semantics)
      (Hguard :
        forall s,
          guard semantics s = true ->
          fast_path_precondition semantics s)
      (Hfast :
        forall s,
          guard semantics s = true ->
          contextual_refinement semantics
            (specialized semantics s)
            (generic semantics s))
      (Hdeopt :
        forall s,
          guard semantics s = false ->
          contextual_refinement semantics
            (generic semantics (deopt semantics s))
            (generic semantics s))
      : CapabilityBridge semantics :=
    {| GuardFacts := fun s => guard semantics s = true;
       FastFacts := fun s => guard semantics s = true;
       DeoptFacts := fun s => guard semantics s = false;
       establish_guard_facts := fun _ H => H;
       establish_fast_facts := fun _ H => H;
       establish_deopt_facts := fun _ H => H;
       guard_sufficient_from_facts := Hguard;
       guarded_refinement_from_facts := Hfast;
       deopt_preservation_from_facts := Hdeopt |}.

  Definition assemble_stage_obligations
      (semantics : Semantics)
      (Hguard :
        forall s,
          guard semantics s = true ->
          fast_path_precondition semantics s)
      (Hfast :
        forall s,
          guard semantics s = true ->
          contextual_refinement semantics
            (specialized semantics s)
            (generic semantics s))
      (Hdeopt :
        forall s,
          guard semantics s = false ->
          contextual_refinement semantics
            (generic semantics (deopt semantics s))
            (generic semantics s))
      : ProofObligations semantics :=
    discharge_capability_bridge semantics
      (bridge_from_stage_obligations semantics Hguard Hfast Hdeopt).

  Theorem conditional_contextual_refinement :
    forall semantics (bridge : CapabilityBridge semantics) s,
      contextual_refinement semantics
        (dispatch semantics s)
        (generic semantics s).
  Proof.
    intros semantics bridge s.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact (discharge_capability_bridge semantics bridge).
  Qed.
End CPythonEffectBridges.

Print Assumptions CPythonSpecialization.conditional_contextual_refinement.
Print Assumptions CPythonEffectBridges.conditional_contextual_refinement.
Print Assumptions CPythonEffectBridges.typed_conditional_contextual_refinement.
