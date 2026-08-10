From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_cd87df96993499079813.
  Import CPythonCallKw.

  Definition repair_identity : string := "cd87df969934990798131db32e81eb85cd4d7ae350be5b700d6c6ccc78a61ef2".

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
End GuardRepair_cd87df96993499079813.

Print Assumptions GuardRepair_cd87df96993499079813.repaired_guard_refinement.
Print Assumptions GuardRepair_cd87df96993499079813.repair_excludes_known_failure.
