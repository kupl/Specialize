(** Generated source certificate for CPython 3.14.6
    (c63aec69bd59c55314c06c23f4c22c03de76fe45); do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
Module BinaryOpExtendConstructionExtracted__artifact_f6b803511589ab1da6f7.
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
  Definition action_contract_name : string :=
    "descriptor action refines _PyEval_BinaryOps[oparg] under descriptor guard".
  Record InstalledInput := {
    installed_state : State;
    installed_stack_shape : exists rhs lhs rest,
      stack installed_state = rhs :: lhs :: rest;
    installed_action_contract : action_contract installed_state;
  }.
  Theorem source_guard_sufficient : forall input,
    guard_extend (installed_state input) = true ->
    fast_path_precondition (installed_state input).
  Proof. intros input Hg. apply guard_sufficient; [exact Hg|apply installed_stack_shape]. Qed.
  Theorem source_refinement : forall input,
    guard_extend (installed_state input) = true ->
    contextual_refinement (specialized_extend (installed_state input))
      (generic_binary_op (installed_state input)).
  Proof. intros input Hg. apply refinement; [apply installed_action_contract|exact Hg]. Qed.
  Theorem source_deopt_preservation : forall input,
    guard_extend (installed_state input) = false ->
    contextual_refinement (generic_binary_op (deopt (installed_state input)))
      (generic_binary_op (installed_state input)).
  Proof. intros input Hguard. apply deopt_preservation. exact Hguard. Qed.
End BinaryOpExtendConstructionExtracted__artifact_f6b803511589ab1da6f7.
Print Assumptions BinaryOpExtendConstructionExtracted__artifact_f6b803511589ab1da6f7.source_refinement.
