(** Generated from one source-isolated CPython CALL_KW
    capability in 3.16.0a0 (1d90627f1660253b30e5efc2ca092a6231737993).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodConstructionExtracted__artifact_b7656ca2dabb729abf01.
  Import CPythonCallKw.
  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "1d90627f1660253b30e5efc2ca092a6231737993".

  (** Emitted only after checking the generic recursion entry, the unchecked
      [_PUSH_FRAME], and the absence of the recursion guard in this rule. *)
  Theorem source_call_kw_bound_method_refinement_refuted :
    guard_call_kw_bound_method bound_method_recursion_counterexample = true /\
    ~ contextual_refinement
        (specialized_call_kw_bound_method
          bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample).
  Proof.
    split.
    - exact bound_method_extracted_guard_allows_recursion_counterexample.
    - exact
        call_kw_bound_method_extracted_guard_not_sufficient_for_refinement.
  Qed.
End CallKwBoundMethodConstructionExtracted__artifact_b7656ca2dabb729abf01.

Print Assumptions
  CallKwBoundMethodConstructionExtracted__artifact_b7656ca2dabb729abf01.source_call_kw_bound_method_refinement_refuted.
