(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Do not edit. *)
From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallNonPyGeneral CallFixedPurpose.

Import ListNotations.
Open Scope string_scope.

Module CallFixedPurposeOneArgConstructionExtracted.
  Import CPythonCallNonPyGeneral CPythonCallFixedPurpose.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".

  Inductive SuccessfulFixedPurposeSourcePath : FixedPurposeKind -> Type :=
  | BuiltinOSourcePath : SuccessfulFixedPurposeSourcePath CallBuiltinO
  | LenSourcePath : SuccessfulFixedPurposeSourcePath CallLen.
  Record FixedPurposeInstalledInput (kind : FixedPurposeKind) : Type := {
    installed_fixed_source_path : SuccessfulFixedPurposeSourcePath kind;
    installed_fixed_state : FixedPurposeState;
    installed_fixed_source_precondition :
      fixed_source_precondition kind installed_fixed_state;
    installed_fixed_direct_contract :
      fixed_direct_contract kind installed_fixed_state;
  }.
  Arguments installed_fixed_source_path {kind} _.
  Arguments installed_fixed_state {kind} _.
  Arguments installed_fixed_source_precondition {kind} _.
  Arguments installed_fixed_direct_contract {kind} _.
  Theorem source_fixed_precondition_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_source_precondition kind (installed_fixed_state input).
  Proof. intros kind input; exact (installed_fixed_source_precondition input). Qed.
  Theorem source_fixed_runtime_sound :
    forall kind (input : FixedPurposeInstalledInput kind),
      fixed_direct_contract kind (installed_fixed_state input).
  Proof. intros kind input; exact (installed_fixed_direct_contract input). Qed.

  (** CALL_LEN's CompCert path must not inherit the historical whole-call
      equality stored in [FixedPurposeInstalledInput].  Its input carries
      only the extracted arity fact, the cache-identity adequacy frontier,
      the two source-derived generic residual conditions, and periodic
      quiescence. *)
  Record FixedPurposeLenInstalledInput : Type := {
    installed_len_source_path : SuccessfulFixedPurposeSourcePath CallLen;
    installed_len_state : FixedPurposeState;
    installed_len_source_precondition :
      fixed_source_precondition CallLen installed_len_state;
    installed_len_cache_adequacy :
      fixed_len_cache_adequate installed_len_state = true;
    installed_len_recursion_entry :
      fixed_len_generic_recursion_entry installed_len_state = true;
    installed_len_result_validation :
      fixed_len_result_validation_preserves installed_len_state = true;
    installed_len_periodic_quiescence :
      periodic_exception (fixed_non_py_state installed_len_state) = None;
  }.
  Theorem source_fixed_len_precondition_sound :
    forall input : FixedPurposeLenInstalledInput,
      fixed_source_precondition CallLen (installed_len_state input).
  Proof. intros input; exact (installed_len_source_precondition input). Qed.
  Theorem source_fixed_len_observable_boundary_sound :
    forall input : FixedPurposeLenInstalledInput,
      fixed_len_observable_boundary (installed_len_state input).
  Proof.
    intros input. repeat split.
    - exact (installed_len_cache_adequacy input).
    - exact (installed_len_recursion_entry input).
    - exact (installed_len_result_validation input).
    - exact (installed_len_periodic_quiescence input).
  Qed.
End CallFixedPurposeOneArgConstructionExtracted.
Print Assumptions
  CallFixedPurposeOneArgConstructionExtracted.source_fixed_runtime_sound.
Print Assumptions
  CallFixedPurposeOneArgConstructionExtracted.source_fixed_len_observable_boundary_sound.
