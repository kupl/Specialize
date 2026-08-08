From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_57a359bad883e19c27e4.
  Import CPythonCallKw.

  Definition repair_identity : string := "57a359bad883e19c27e4b609f529d1bc120c2125e74b24fc82ce936dd46c4541".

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
End GuardRepair_57a359bad883e19c27e4.

Print Assumptions GuardRepair_57a359bad883e19c27e4.repaired_guard_refinement.
Print Assumptions GuardRepair_57a359bad883e19c27e4.repair_excludes_known_failure.
