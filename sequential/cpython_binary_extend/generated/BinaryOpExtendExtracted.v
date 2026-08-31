(** Portable relation-valued wrapper for the source-bound aggregate proof.
    The automatic pipeline constructs [CertifiedInstalledInput] from the
    kernel-checked CompCert row certificate; no helper denotation is assumed
    by this module. *)
From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
From CRIS.cpython_binary_extend.generated Require Import
  BinaryOpExtendConstructionExtracted.
From CRIS.cpython_common Require Import Specialization.

Import ListNotations.
Open Scope string_scope.

Module BinaryOpExtendExtracted.
  Import CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string :=
    "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition opcode_name : string := "BINARY_OP_EXTEND".

  Definition Input := CertifiedInstalledInput.
  Definition extracted_source_input (input : Input) : InstalledInput :=
    certified_installed_input input.
  Definition extracted_state (input : Input) :=
    installed_state (extracted_source_input input).
  Definition extracted_guard (input : Input) :=
    guard_extend (extracted_state input).
  Definition extracted_fast_completions (input : Input) :=
    installed_fast_completions (extracted_source_input input).
  Definition extracted_generic_completions (input : Input) :=
    installed_generic_completions (extracted_source_input input).
  Definition extracted_specialized (input : Input) : outcome_relation :=
    specialized_extend_relation
      (extracted_state input) (extracted_fast_completions input).
  Definition extracted_generic (input : Input) : outcome_relation :=
    generic_binary_op_relation
      (extracted_state input) (extracted_generic_completions input).
  Definition extracted_deopt (input : Input) := input.
  Definition extracted_fast_path_precondition (input : Input) :=
    fast_path_precondition (extracted_state input).

  Theorem extracted_action_agreement : forall input,
    action_relational_contract
      (extracted_fast_completions input)
      (extracted_generic_completions input).
  Proof. intros input. apply certified_relation_evidence. Qed.

  Theorem extracted_guard_sufficient : forall input,
    extracted_guard input = true ->
    extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply source_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement : forall input,
    extracted_guard input = true ->
    contextual_relational_refinement
      (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard.
    apply source_refinement.
    - apply extracted_action_agreement.
    - exact Hguard.
  Qed.

  Theorem extracted_deopt_preservation : forall input,
    extracted_guard input = false ->
    contextual_relational_refinement
      (extracted_generic (extracted_deopt input))
      (extracted_generic input).
  Proof.
    intros input Hguard.
    apply source_deopt_preservation. exact Hguard.
  Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := Input;
       CPythonSpecialization.Outcome := outcome_relation;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement :=
         contextual_relational_refinement |}.

  Definition extracted_proof_obligations :
    CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply CPythonEffectBridges.assemble_stage_obligations.
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Definition extracted_dispatch (input : Input) : outcome_relation :=
    CPythonSpecialization.dispatch extracted_semantics input.

  Theorem extracted_conditional_contextual_refinement : forall input,
    contextual_relational_refinement
      (extracted_dispatch input) (extracted_generic input).
  Proof.
    exact (CPythonSpecialization.conditional_contextual_refinement
      extracted_semantics extracted_proof_obligations).
  Qed.

  Theorem extracted_dispatch_matches_generic : forall input outcome,
    extracted_dispatch input outcome <-> extracted_generic input outcome.
  Proof.
    intros input outcome.
    exact (extracted_conditional_contextual_refinement input outcome).
  Qed.
End BinaryOpExtendExtracted.

Print Assumptions BinaryOpExtendExtracted.extracted_action_agreement.
Print Assumptions
  BinaryOpExtendExtracted.extracted_conditional_contextual_refinement.
Print Assumptions BinaryOpExtendExtracted.extracted_dispatch_matches_generic.
