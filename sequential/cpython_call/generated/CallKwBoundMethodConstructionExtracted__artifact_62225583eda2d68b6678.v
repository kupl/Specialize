(** Generated from one source-isolated CPython CALL_KW
    capability in 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodConstructionExtracted__artifact_62225583eda2d68b6678.
  Import CPythonCallKw.
  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".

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
End CallKwBoundMethodConstructionExtracted__artifact_62225583eda2d68b6678.

Print Assumptions
  CallKwBoundMethodConstructionExtracted__artifact_62225583eda2d68b6678.source_call_kw_bound_method_refinement_refuted.
