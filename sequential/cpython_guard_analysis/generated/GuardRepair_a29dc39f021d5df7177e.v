From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_a29dc39f021d5df7177e.
  Import CPythonCallKw.

  Definition repair_identity : string := "a29dc39f021d5df7177e5eb23fff5eec8d8d8228afffc99a52a28e873f24ec98".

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
End GuardRepair_a29dc39f021d5df7177e.

Print Assumptions GuardRepair_a29dc39f021d5df7177e.repaired_guard_refinement.
Print Assumptions GuardRepair_a29dc39f021d5df7177e.repair_excludes_known_failure.
