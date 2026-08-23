From Stdlib Require Import List ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_common Require Import Specialization TemplateCore.

Import ListNotations.
Open Scope Z_scope.

(** Soundness theorem for the exact compact-integer binary specialization
    template.  This module is independent of opcode names and concrete
    helpers.  A generated rule supplies an [Instance] certificate binding its
    extracted guard/action to an operation, generic semantics, and reviewed
    helper contract. *)
Module CompactIntBinaryTemplate.
  Import CPythonAddInt.

  (** Logical shape obtained by lowering the three reviewed fast-action
      assertions: exact left, exact right, and both compact.  A generated
      instance supplies the source-derived predicate and proves that its
      extracted assertions have exactly this shape. *)
  Definition source_action_precondition (s : State) : Prop :=
    exists lhs rhs rest,
      stack s = VExactInt rhs :: VExactInt lhs :: rest /\
      is_compact_payload lhs = true /\
      is_compact_payload rhs = true.

  Record Instance : Type := {
    operation : int_operator;
    generic : State -> Outcome;
    helper : Z -> Z -> value;
    extracted_guard : State -> bool;
    extracted_specialized : State -> Outcome;
    action_precondition : State -> Prop;

    guard_binding :
      forall s, extracted_guard s = guard_add_int s;
    action_precondition_binding :
      forall s,
        action_precondition s <-> source_action_precondition s;
    guard_sufficiency :
      forall s,
        extracted_guard s = true -> action_precondition s;
    specialized_binding :
      forall s,
        extracted_specialized s =
          if extracted_guard s then
            match stack s with
            | VExactInt rhs :: VExactInt lhs :: rest =>
                finish s rest (helper lhs rhs)
            | _ => raise_without_pop s EInternalInvariant
            end
          else Deoptimized (deopt s);
    helper_contract :
      forall lhs rhs,
        is_compact_payload lhs = true ->
        is_compact_payload rhs = true ->
        helper lhs rhs = VExactInt (operation lhs rhs);
    generic_agreement :
      forall s lhs rhs rest,
        stack s = VExactInt rhs :: VExactInt lhs :: rest ->
        generic s = finish s rest (VExactInt (operation lhs rhs));
  }.

  Definition fast_path_precondition (instance : Instance) (s : State) : Prop :=
    action_precondition instance s.

  Theorem guard_sufficient :
    forall instance s,
      extracted_guard instance s = true ->
      fast_path_precondition instance s.
  Proof.
    intros instance s Hguard.
    apply (guard_sufficiency instance s Hguard).
  Qed.

  Theorem guarded_refinement :
    forall instance s,
      extracted_guard instance s = true ->
      contextual_refinement
        (extracted_specialized instance s)
        (generic instance s).
  Proof.
    intros instance s Hguard.
    pose proof (guard_sufficient instance s Hguard) as Hpre.
    apply (proj1 (action_precondition_binding instance s)) in Hpre.
    destruct Hpre as
      (lhs & rhs & rest & Hstack & Hlhs_compact & Hrhs_compact).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    rewrite (specialized_binding instance s) in Hobs.
    rewrite Hguard, Hstack in Hobs.
    rewrite (helper_contract instance lhs rhs Hlhs_compact Hrhs_compact) in Hobs.
    rewrite (generic_agreement instance s lhs rhs rest Hstack).
    exact Hobs.
  Qed.

  Theorem deopt_preservation :
    forall instance s,
      extracted_guard instance s = false ->
      contextual_refinement
        (generic instance (deopt s))
        (generic instance s).
  Proof.
    intros instance s _.
    apply contextual_refinement_refl.
  Qed.

  Definition core_interface : TemplateCore.ObservationInterface :=
    {| TemplateCore.State := CPythonAddInt.State;
       TemplateCore.Outcome := CPythonAddInt.Outcome;
       TemplateCore.Observation := CPythonAddInt.observation;
       TemplateCore.observes := CPythonAddInt.outcome_observes |}.

  Definition core_semantics (instance : Instance)
      : TemplateCore.Semantics core_interface.
  Proof.
    exact (@TemplateCore.Build_Semantics core_interface
      (extracted_guard instance)
      (fast_path_precondition instance)
      (extracted_specialized instance)
      (generic instance)
      CPythonAddInt.deopt).
  Defined.

  Definition core_proof_obligations (instance : Instance)
      : TemplateCore.ProofObligations core_interface
          (core_semantics instance).
  Proof.
    constructor.
    - apply guard_sufficient.
    - apply guarded_refinement.
    - apply deopt_preservation.
  Defined.

  Theorem core_conditional_contextual_refinement :
    forall instance state,
      TemplateCore.contextual_refinement core_interface
        (TemplateCore.dispatch core_interface
          (core_semantics instance) state)
        (generic instance state).
  Proof.
    intros instance.
    apply TemplateCore.conditional_contextual_refinement.
    exact (core_proof_obligations instance).
  Qed.

  Definition semantics (instance : Instance)
      : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard instance;
       CPythonSpecialization.fast_path_precondition :=
         fast_path_precondition instance;
       CPythonSpecialization.specialized := extracted_specialized instance;
       CPythonSpecialization.generic := generic instance;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement :=
         contextual_refinement |}.

  Definition proof_obligations (instance : Instance)
      : CPythonSpecialization.ProofObligations (semantics instance).
  Proof.
    constructor.
    - apply guard_sufficient.
    - apply guarded_refinement.
    - apply deopt_preservation.
  Defined.

  Theorem conditional_contextual_refinement :
    forall instance s,
      contextual_refinement
        (CPythonSpecialization.dispatch (semantics instance) s)
        (generic instance s).
  Proof.
    intros instance.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact (proof_obligations instance).
  Qed.

  Definition dispatch (instance : Instance) (s : State) : Outcome :=
    match extracted_specialized instance s with
    | Deoptimized s' => generic instance s'
    | out => out
    end.

  (** Equality is stronger than the contextual refinement needed by the CRIS
      one-function wrapper and lets its generic lifting theorem remain
      template-independent. *)
  Theorem dispatch_matches_generic :
    forall instance s,
      dispatch instance s = generic instance s.
  Proof.
    intros instance s.
    destruct (extracted_guard instance s) eqn:Hguard.
    - pose proof (guard_sufficient instance s Hguard) as Hpre.
      apply (proj1 (action_precondition_binding instance s)) in Hpre.
      destruct Hpre as
        (lhs & rhs & rest & Hstack & Hlhs_compact & Hrhs_compact).
      unfold dispatch.
      rewrite (specialized_binding instance s).
      rewrite Hguard, Hstack.
      rewrite (helper_contract instance lhs rhs Hlhs_compact Hrhs_compact).
      apply eq_sym.
      apply generic_agreement.
      exact Hstack.
    - unfold dispatch.
      rewrite (specialized_binding instance s).
      rewrite Hguard.
      reflexivity.
  Qed.
End CompactIntBinaryTemplate.

(** Guard-directed variant used when the generic transition itself was
    extracted from CPython source under the specialization context.  The
    behavior outside that context is an arbitrary [generic_fallback]; no
    complete hand-written generic opcode model is required by this theorem. *)
Module GuardDirectedCompactIntBinaryTemplate.
  Import CPythonAddInt.

  Definition source_action_precondition (s : State) : Prop :=
    exists lhs rhs rest,
      stack s = VExactInt rhs :: VExactInt lhs :: rest /\
      is_compact_payload lhs = true /\
      is_compact_payload rhs = true.

  Record Instance : Type := {
    operation : int_operator;
    generic : State -> Outcome;
    helper : Z -> Z -> value;
    extracted_guard : State -> bool;
    extracted_specialized : State -> Outcome;
    action_precondition : State -> Prop;

    action_precondition_binding :
      forall s,
        action_precondition s <-> source_action_precondition s;
    guard_sufficiency :
      forall s,
        extracted_guard s = true -> action_precondition s;
    specialized_binding :
      forall s,
        extracted_specialized s =
          if extracted_guard s then
            match stack s with
            | VExactInt rhs :: VExactInt lhs :: rest =>
                finish s rest (helper lhs rhs)
            | _ => raise_without_pop s EInternalInvariant
            end
          else Deoptimized (deopt s);
    helper_contract :
      forall lhs rhs,
        is_compact_payload lhs = true ->
        is_compact_payload rhs = true ->
        helper lhs rhs = VExactInt (operation lhs rhs);
    generic_path_agreement :
      forall s lhs rhs rest,
        stack s = VExactInt rhs :: VExactInt lhs :: rest ->
        is_compact_payload lhs = true ->
        is_compact_payload rhs = true ->
        generic s = finish s rest (VExactInt (operation lhs rhs));
    deopt_generic_preservation :
      forall s,
        extracted_guard s = false -> generic (deopt s) = generic s;
  }.

  Definition fast_path_precondition (instance : Instance) (s : State) : Prop :=
    action_precondition instance s.

  Theorem guard_sufficient :
    forall instance s,
      extracted_guard instance s = true ->
      fast_path_precondition instance s.
  Proof.
    intros instance s Hguard.
    apply (guard_sufficiency instance s Hguard).
  Qed.

  Theorem guarded_refinement :
    forall instance s,
      extracted_guard instance s = true ->
      contextual_refinement
        (extracted_specialized instance s)
        (generic instance s).
  Proof.
    intros instance s Hguard.
    pose proof (guard_sufficient instance s Hguard) as Hpre.
    apply (proj1 (action_precondition_binding instance s)) in Hpre.
    destruct Hpre as
      (lhs & rhs & rest & Hstack & Hlhs_compact & Hrhs_compact).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    rewrite (specialized_binding instance s) in Hobs.
    rewrite Hguard, Hstack in Hobs.
    rewrite (helper_contract instance lhs rhs Hlhs_compact Hrhs_compact) in Hobs.
    rewrite (generic_path_agreement instance s lhs rhs rest Hstack
      Hlhs_compact Hrhs_compact).
    exact Hobs.
  Qed.

  Theorem deopt_preservation :
    forall instance s,
      extracted_guard instance s = false ->
      contextual_refinement
        (generic instance (deopt s))
        (generic instance s).
  Proof.
    intros instance s Hguard.
    rewrite (deopt_generic_preservation instance s Hguard).
    apply contextual_refinement_refl.
  Qed.

  Definition semantics (instance : Instance)
      : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard instance;
       CPythonSpecialization.fast_path_precondition :=
         fast_path_precondition instance;
       CPythonSpecialization.specialized := extracted_specialized instance;
       CPythonSpecialization.generic := generic instance;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement :=
         contextual_refinement |}.

  Definition proof_obligations (instance : Instance)
      : CPythonSpecialization.ProofObligations (semantics instance).
  Proof.
    constructor.
    - apply guard_sufficient.
    - apply guarded_refinement.
    - apply deopt_preservation.
  Defined.

  Theorem conditional_contextual_refinement :
    forall instance s,
      contextual_refinement
        (CPythonSpecialization.dispatch (semantics instance) s)
        (generic instance s).
  Proof.
    intros instance.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact (proof_obligations instance).
  Qed.

  Definition dispatch (instance : Instance) (s : State) : Outcome :=
    match extracted_specialized instance s with
    | Deoptimized s' => generic instance s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall instance s,
      dispatch instance s = generic instance s.
  Proof.
    intros instance s.
    destruct (extracted_guard instance s) eqn:Hguard.
    - pose proof (guard_sufficient instance s Hguard) as Hpre.
      apply (proj1 (action_precondition_binding instance s)) in Hpre.
      destruct Hpre as
        (lhs & rhs & rest & Hstack & Hlhs_compact & Hrhs_compact).
      unfold dispatch.
      rewrite (specialized_binding instance s).
      rewrite Hguard, Hstack.
      rewrite (helper_contract instance lhs rhs Hlhs_compact Hrhs_compact).
      apply eq_sym.
      apply generic_path_agreement; assumption.
    - unfold dispatch.
      rewrite (specialized_binding instance s).
      rewrite Hguard.
      apply deopt_generic_preservation.
      exact Hguard.
  Qed.
End GuardDirectedCompactIntBinaryTemplate.

(** Soundness theorem for CPython's consuming exact-integer binary
    specializations.  Unlike [CompactIntBinaryTemplate], this template does
    not assume compact payloads: its reviewed [_PyLong_*] helper contract is
    valid for every exact built-in integer in the model. *)
Module ExactIntBinaryTemplate.
  Import CPythonAddInt.

  Record Instance : Type := {
    operation : int_operator;
    generic : State -> Outcome;
    helper : Z -> Z -> value;
    extracted_guard : State -> bool;
    extracted_specialized : State -> Outcome;

    guard_binding :
      forall s, extracted_guard s = guard_exact_int_binary s;
    specialized_binding :
      forall s,
        extracted_specialized s =
          if extracted_guard s then
            match stack s with
            | VExactInt rhs :: VExactInt lhs :: rest =>
                finish s rest (helper lhs rhs)
            | _ => raise_without_pop s EInternalInvariant
            end
          else Deoptimized (deopt s);
    helper_contract :
      forall lhs rhs,
        helper lhs rhs = VExactInt (operation lhs rhs);
    generic_agreement :
      generic_exact_int_agrees generic operation;
  }.

  Definition fast_path_precondition
      (instance : Instance) (s : State) : Prop :=
    exact_int_fast_path_precondition s.

  Theorem guard_sufficient :
    forall instance s,
      extracted_guard instance s = true ->
      fast_path_precondition instance s.
  Proof.
    intros instance s Hguard.
    unfold fast_path_precondition.
    rewrite (guard_binding instance s) in Hguard.
    apply exact_int_guard_sufficient.
    exact Hguard.
  Qed.

  Theorem guarded_refinement :
    forall instance s,
      extracted_guard instance s = true ->
      contextual_refinement
        (extracted_specialized instance s)
        (generic instance s).
  Proof.
    intros instance s Hguard.
    pose proof (guard_sufficient instance s Hguard) as Hpre.
    destruct Hpre as (lhs & rhs & rest & Hstack).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    rewrite (specialized_binding instance s) in Hobs.
    rewrite Hguard, Hstack in Hobs.
    rewrite (helper_contract instance lhs rhs) in Hobs.
    rewrite (generic_agreement instance s lhs rhs rest Hstack).
    exact Hobs.
  Qed.

  Theorem deopt_preservation :
    forall instance s,
      extracted_guard instance s = false ->
      contextual_refinement
        (generic instance (deopt s))
        (generic instance s).
  Proof.
    intros instance s _.
    apply contextual_refinement_refl.
  Qed.

  Definition core_interface : TemplateCore.ObservationInterface :=
    {| TemplateCore.State := State;
       TemplateCore.Outcome := Outcome;
       TemplateCore.Observation := observation;
       TemplateCore.observes := outcome_observes |}.

  Definition core_semantics (instance : Instance)
      : TemplateCore.Semantics core_interface.
  Proof.
    exact (@TemplateCore.Build_Semantics core_interface
      (extracted_guard instance)
      (fast_path_precondition instance)
      (extracted_specialized instance)
      (generic instance)
      deopt).
  Defined.

  Definition core_proof_obligations (instance : Instance)
      : TemplateCore.ProofObligations core_interface
          (core_semantics instance).
  Proof.
    constructor.
    - apply guard_sufficient.
    - apply guarded_refinement.
    - apply deopt_preservation.
  Defined.

  Theorem core_conditional_contextual_refinement :
    forall instance state,
      TemplateCore.contextual_refinement core_interface
        (TemplateCore.dispatch core_interface
          (core_semantics instance) state)
        (generic instance state).
  Proof.
    intros instance.
    apply TemplateCore.conditional_contextual_refinement.
    exact (core_proof_obligations instance).
  Qed.

  Definition semantics (instance : Instance)
      : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard instance;
       CPythonSpecialization.fast_path_precondition :=
         fast_path_precondition instance;
       CPythonSpecialization.specialized := extracted_specialized instance;
       CPythonSpecialization.generic := generic instance;
       CPythonSpecialization.deopt := deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}.

  Definition proof_obligations (instance : Instance)
      : CPythonSpecialization.ProofObligations (semantics instance).
  Proof.
    constructor.
    - apply guard_sufficient.
    - apply guarded_refinement.
    - apply deopt_preservation.
  Defined.

  Theorem conditional_contextual_refinement :
    forall instance s,
      contextual_refinement
        (CPythonSpecialization.dispatch (semantics instance) s)
        (generic instance s).
  Proof.
    intros instance.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact (proof_obligations instance).
  Qed.

  Definition dispatch (instance : Instance) (s : State) : Outcome :=
    match extracted_specialized instance s with
    | Deoptimized s' => generic instance s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall instance s,
      dispatch instance s = generic instance s.
  Proof.
    intros instance s.
    destruct (extracted_guard instance s) eqn:Hguard.
    - pose proof (guard_sufficient instance s Hguard) as Hpre.
      destruct Hpre as (lhs & rhs & rest & Hstack).
      unfold dispatch.
      rewrite (specialized_binding instance s).
      rewrite Hguard, Hstack.
      rewrite (helper_contract instance lhs rhs).
      apply eq_sym.
      apply generic_agreement.
      exact Hstack.
    - unfold dispatch.
      rewrite (specialized_binding instance s).
      rewrite Hguard.
      reflexivity.
  Qed.
End ExactIntBinaryTemplate.

Print Assumptions CompactIntBinaryTemplate.guard_sufficient.
Print Assumptions CompactIntBinaryTemplate.guarded_refinement.
Print Assumptions CompactIntBinaryTemplate.deopt_preservation.
Print Assumptions CompactIntBinaryTemplate.core_conditional_contextual_refinement.
Print Assumptions CompactIntBinaryTemplate.conditional_contextual_refinement.
Print Assumptions CompactIntBinaryTemplate.dispatch_matches_generic.
Print Assumptions ExactIntBinaryTemplate.guard_sufficient.
Print Assumptions ExactIntBinaryTemplate.guarded_refinement.
Print Assumptions ExactIntBinaryTemplate.deopt_preservation.
Print Assumptions
  ExactIntBinaryTemplate.core_conditional_contextual_refinement.
Print Assumptions
  ExactIntBinaryTemplate.conditional_contextual_refinement.
Print Assumptions ExactIntBinaryTemplate.dispatch_matches_generic.
