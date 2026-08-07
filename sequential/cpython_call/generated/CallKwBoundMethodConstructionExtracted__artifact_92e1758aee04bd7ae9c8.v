(** Generated from one source-isolated CPython CALL_KW
    capability in 3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwBoundMethodConstructionExtracted__artifact_92e1758aee04bd7ae9c8.
  Import CPythonCallKw.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".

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
End CallKwBoundMethodConstructionExtracted__artifact_92e1758aee04bd7ae9c8.

Print Assumptions
  CallKwBoundMethodConstructionExtracted__artifact_92e1758aee04bd7ae9c8.source_call_kw_bound_method_refinement_refuted.
