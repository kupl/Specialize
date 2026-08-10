(** Generated from CPython's fixed-purpose CALL installers,
    generic CALL macro, and three specialized macros in
    3.14.6+ (8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module CallPurposeConstructionExtracted__artifact_96ed810279d4389e172b.
  Import CPythonCallPurpose.

  Definition source_version : string :=
    "3.14.6+".
  Definition source_commit : string := "8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition specialization_source_file : string :=
    "Python/specialize.c".
  Definition target_names : list string :=
    ["CALL_BUILTIN_CLASS"; "CALL_ISINSTANCE"; "CALL_LIST_APPEND"].
  Definition installation_lines : list nat := [1987; 2165; 2044].
  Definition execution_lines : list nat := [4227; 4374; 4399].
  Definition generic_call_line : nat := 3836.
  Definition generic_call_protocol : string :=
    "consuming-vectorcall-with-instrumentation-events".
  Definition generic_periodic_helper : string :=
    "inline-handle-pending".
  Definition generic_periodic_definition_source_file : string :=
    "Python/bytecodes.c".
  Definition generic_periodic_definition_line : nat :=
    155.
  Definition generic_periodic_suppression_condition : string :=
    "".
  Definition verification_failure_region_targets : list string :=
    ["CALL_ISINSTANCE"; "CALL_LIST_APPEND"].
  Definition verification_failure_region_witnesses : list string :=
    ["CPythonCallPurpose.isinstance_without_periodic_quiescence_is_refuted"; "CPythonCallPurpose.list_append_without_periodic_quiescence_is_refuted"].

  Inductive SuccessfulSourcePath : PurposeKind -> Prop :=
  | source_builtin_class : SuccessfulSourcePath CallBuiltinClass
  | source_isinstance : SuccessfulSourcePath CallIsInstance
  | source_list_append : SuccessfulSourcePath CallListAppend.

  Record InstalledInput (kind : PurposeKind) : Type := {
    installed_state : PurposeState;
    installed_source_path : SuccessfulSourcePath kind;
    installed_source_precondition :
      source_precondition kind installed_state;
    installed_hybrid_contract : purpose_contract kind installed_state;
  }.

  Theorem source_precondition_sound :
    forall kind (input : InstalledInput kind),
      source_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_source_precondition kind input). Qed.

  Theorem source_contract_explicit :
    forall kind (input : InstalledInput kind),
      purpose_contract kind (installed_state kind input).
  Proof. intros kind input. exact (installed_hybrid_contract kind input). Qed.

  Theorem source_isinstance_periodic_failure_region :
    source_precondition CallIsInstance periodic_counterexample /\
    guard_purpose CallIsInstance periodic_counterexample = true /\
    ~ contextual_refinement
        (specialized_purpose_call CallIsInstance periodic_counterexample)
        (generic_purpose_call CallIsInstance periodic_counterexample).
  Proof.
    exact isinstance_without_periodic_quiescence_is_refuted.
  Qed.

  Theorem source_list_append_periodic_failure_region :
    source_precondition
      CallListAppend list_append_periodic_counterexample /\
    guard_purpose
      CallListAppend list_append_periodic_counterexample = true /\
    ~ contextual_refinement
        (specialized_purpose_call
          CallListAppend list_append_periodic_counterexample)
        (generic_purpose_call
          CallListAppend list_append_periodic_counterexample).
  Proof.
    exact list_append_without_periodic_quiescence_is_refuted.
  Qed.

  Theorem source_purpose_refinement :
    forall kind (input : InstalledInput kind),
      guard_purpose kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_purpose_call kind (installed_state kind input))
        (generic_purpose_call kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply purpose_refinement.
    - apply source_precondition_sound.
    - apply source_contract_explicit.
    - exact Hguard.
  Qed.
End CallPurposeConstructionExtracted__artifact_96ed810279d4389e172b.

Print Assumptions
  CallPurposeConstructionExtracted__artifact_96ed810279d4389e172b.source_precondition_sound.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_96ed810279d4389e172b.source_contract_explicit.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_96ed810279d4389e172b.source_isinstance_periodic_failure_region.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_96ed810279d4389e172b.source_list_append_periodic_failure_region.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_96ed810279d4389e172b.source_purpose_refinement.
