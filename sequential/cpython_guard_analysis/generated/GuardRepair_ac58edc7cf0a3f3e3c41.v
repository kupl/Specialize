From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_ac58edc7cf0a3f3e3c41.
  Import CPythonCallKw.

  Definition repair_identity : string := "ac58edc7cf0a3f3e3c41b87b2cb7c043fe41b9ffdd1530d89a0aad2b7a86789c".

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
End GuardRepair_ac58edc7cf0a3f3e3c41.

Print Assumptions GuardRepair_ac58edc7cf0a3f3e3c41.repaired_guard_refinement.
Print Assumptions GuardRepair_ac58edc7cf0a3f3e3c41.repair_excludes_known_failure.
