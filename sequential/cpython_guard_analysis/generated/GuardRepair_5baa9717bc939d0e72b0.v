From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_5baa9717bc939d0e72b0.
  Import CPythonCallKw.

  Definition repair_identity : string := "5baa9717bc939d0e72b064eb73d3e95d95dfa4231328f5334e373933ea51d2c0".

  Theorem repaired_guard_refinement : forall s,
    kw_cache_sound s ->
    guard_call_kw_bound_method_guarded s = true ->
    contextual_refinement
      (specialized_call_kw_bound_method s) (generic_call_kw s).
  Proof. intros s Hsound Hguard; apply call_kw_bound_method_guarded_refinement; assumption. Qed.

  Theorem repair_excludes_known_failure :
    guard_call_kw_bound_method_guarded
      bound_method_recursion_counterexample = false.
  Proof. reflexivity. Qed.
End GuardRepair_5baa9717bc939d0e72b0.

Print Assumptions GuardRepair_5baa9717bc939d0e72b0.repaired_guard_refinement.
Print Assumptions GuardRepair_5baa9717bc939d0e72b0.repair_excludes_known_failure.
