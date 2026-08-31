(** Generated source certificate for CPython 3.14.6
    (c63aec69bd59c55314c06c23f4c22c03de76fe45); do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
Module BinaryOpExtendConstructionExtracted.
  Import CPythonBinaryOpExtend.
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition descriptor_layout_protocol : string :=
    "guard-only-three-field".
  Definition descriptor_table_sha256 : string :=
    "0367b1d64f20b5804db57700440f4022416a838e9870764f3ceebc540b31046b".
  Definition descriptor_count : nat := 14.
  Definition generic_success_cleanup_protocol : string :=
    "consuming-decref-inputs".
  Definition guard_exit_primitive : string := "DEOPT_IF".
  Definition action_error_primitive : string :=
    "ERROR_IF".
  Definition action_contract_source : string :=
    "kernel-checked Clight row relation under an arbitrary observation projection".
  Record InstalledInput := {
    installed_state : State;
    installed_stack_shape : exists rhs lhs rest,
      stack installed_state = rhs :: lhs :: rest;
    installed_descriptor_row : nat;
    installed_descriptor_row_bound :
      installed_descriptor_row < descriptor_count;
    installed_fast_completions : completion_relation;
    installed_generic_completions : completion_relation;
  }.
  (** A positive certificate is proof-carrying.  The relation evidence is
      produced by the aggregate CompCert theorem; it is not a handwritten
      semantic field of [InstalledInput]. *)
  Record CertifiedInstalledInput := {
    certified_installed_input : InstalledInput;
    certified_relation_evidence : action_relational_contract
      (installed_fast_completions certified_installed_input)
      (installed_generic_completions certified_installed_input);
  }.
  Theorem source_guard_sufficient : forall input,
    guard_extend (installed_state input) = true ->
    fast_path_precondition (installed_state input).
  Proof. intros input Hg. apply guard_sufficient; [exact Hg|apply installed_stack_shape]. Qed.
  Theorem source_refinement : forall input,
    action_relational_contract
      (installed_fast_completions input)
      (installed_generic_completions input) ->
    guard_extend (installed_state input) = true ->
    contextual_relational_refinement
      (specialized_extend_relation (installed_state input)
        (installed_fast_completions input))
      (generic_binary_op_relation (installed_state input)
        (installed_generic_completions input)).
  Proof.
    intros input Hagreement Hg.
    apply relational_refinement; assumption.
  Qed.
  Theorem source_deopt_preservation : forall input,
    guard_extend (installed_state input) = false ->
    contextual_relational_refinement
      (generic_binary_op_relation
        (deopt_relation (installed_state input))
        (installed_generic_completions input))
      (generic_binary_op_relation (installed_state input)
        (installed_generic_completions input)).
  Proof.
    intros input Hguard.
    apply relational_deopt_preservation. exact Hguard.
  Qed.
End BinaryOpExtendConstructionExtracted.
Print Assumptions BinaryOpExtendConstructionExtracted.source_refinement.
