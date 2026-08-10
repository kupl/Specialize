From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardRepair_e33e59c70ec4d2a351c6.
  Import CPythonCallKw.

  Definition repair_identity : string := "e33e59c70ec4d2a351c67930df7a80a0dc0b747ced8e94473e590f44b46e381a".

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
End GuardRepair_e33e59c70ec4d2a351c6.

Print Assumptions GuardRepair_e33e59c70ec4d2a351c6.repaired_guard_refinement.
Print Assumptions GuardRepair_e33e59c70ec4d2a351c6.repair_excludes_known_failure.
