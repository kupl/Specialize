From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_aeceaedc05d8249cc24c.
  Import CPythonCallKw.

  Definition repair_identity : string := "aeceaedc05d8249cc24cebd9af9d5db7e5c3d3418acaa5e36e9246ba5517c54f".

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
End GuardRepair_aeceaedc05d8249cc24c.

Print Assumptions GuardRepair_aeceaedc05d8249cc24c.repaired_guard_refinement.
Print Assumptions GuardRepair_aeceaedc05d8249cc24c.repair_excludes_known_failure.
