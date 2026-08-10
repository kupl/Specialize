(** Generated from CPython's fixed-purpose CALL installers,
    generic CALL macro, and three specialized macros in
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module CallPurposeConstructionExtracted__artifact_2052c87d9e5c89379d82.
  Import CPythonCallPurpose.

  Definition source_version : string :=
    "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition specialization_source_file : string :=
    "Python/specialize.c".
  Definition target_names : list string :=
    ["CALL_BUILTIN_CLASS"; "CALL_ISINSTANCE"; "CALL_LIST_APPEND"].
  Definition installation_lines : list nat := [1668; 1847; 1725].
  Definition execution_lines : list nat := [4903; 5087; 5094].
  Definition generic_call_line : nat := 4498.
  Definition generic_call_protocol : string :=
    "retained-instrumented-vectorcall-load-special-suppression".
  Definition generic_periodic_helper : string :=
    "check_periodics_at_end".
  Definition generic_periodic_definition_source_file : string :=
    "Python/ceval_macros.h".
  Definition generic_periodic_definition_line : nat :=
    531.
  Definition generic_periodic_suppression_condition : string :=
    "frame -> instr_ptr [ - 1 ] . op . code == LOAD_SPECIAL".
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
End CallPurposeConstructionExtracted__artifact_2052c87d9e5c89379d82.

Print Assumptions
  CallPurposeConstructionExtracted__artifact_2052c87d9e5c89379d82.source_precondition_sound.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_2052c87d9e5c89379d82.source_contract_explicit.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_2052c87d9e5c89379d82.source_isinstance_periodic_failure_region.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_2052c87d9e5c89379d82.source_list_append_periodic_failure_region.
Print Assumptions
  CallPurposeConstructionExtracted__artifact_2052c87d9e5c89379d82.source_purpose_refinement.
