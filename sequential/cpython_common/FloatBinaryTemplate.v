From Stdlib Require Import List ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_float_binary Require Import BinaryOpFloat.
From CRIS.cpython_common Require Import Specialization TemplateCore.

Import ListNotations.
Open Scope Z_scope.

(** Opcode-independent soundness theorem for exact-float binary
    specializations.  Generated rules bind extracted syntax to this record;
    the reusable proof depends only on the exact-float guard, the selected
    mathematical operation, the reviewed helper contract, and agreement of
    the generic path on the guarded region. *)
Module ExactFloatBinaryTemplate.
  Import CPythonAddInt CPythonFloatBinary.

  Record Instance : Type := {
    operation : float_operator;
    generic : State -> Outcome;
    helper : Z -> Z -> value;
    extracted_guard : State -> bool;
    extracted_specialized : State -> Outcome;

    guard_binding :
      forall s, extracted_guard s = guard_float_binary s;
    specialized_binding :
      forall s,
        extracted_specialized s =
          if extracted_guard s then
            match stack s with
            | VFloat rhs :: VFloat lhs :: rest =>
                finish s rest (helper lhs rhs)
            | _ => raise_without_pop s EInternalInvariant
            end
          else Deoptimized (deopt s);
    helper_contract :
      forall lhs rhs, helper lhs rhs = VFloat (operation lhs rhs);
    generic_agreement :
      generic_float_agrees generic operation;
  }.

  Definition fast_path_precondition
      (instance : Instance) (s : State) : Prop :=
    float_binary_fast_path_precondition s.

  Theorem guard_sufficient :
    forall instance s,
      extracted_guard instance s = true ->
      fast_path_precondition instance s.
  Proof.
    intros instance s Hguard.
    unfold fast_path_precondition.
    rewrite (guard_binding instance s) in Hguard.
    apply float_binary_guard_sufficient.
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
End ExactFloatBinaryTemplate.

Print Assumptions ExactFloatBinaryTemplate.guard_sufficient.
Print Assumptions ExactFloatBinaryTemplate.guarded_refinement.
Print Assumptions ExactFloatBinaryTemplate.deopt_preservation.
Print Assumptions
  ExactFloatBinaryTemplate.core_conditional_contextual_refinement.
Print Assumptions
  ExactFloatBinaryTemplate.conditional_contextual_refinement.
Print Assumptions ExactFloatBinaryTemplate.dispatch_matches_generic.
