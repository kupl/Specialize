From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallKw.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_652cbf1ac36fd3b91c81.
  Import CPythonCallPyExactArgs.
  Import CPythonCallKw.

  Definition mutation_identity : string := "652cbf1ac36fd3b91c819268a8017561262bb5abdfbb7ae299210fc9ac435e8b".

  Definition relaxed_guard (s : KwState) : bool :=
    guard_call_kw_bound_method s &&
    Nat.ltb 0 (kw_recursion_remaining s).

  Theorem repaired_guard_safe_relaxation :
    forall s,
      kw_cache_sound s ->
      relaxed_guard s = true ->
      contextual_refinement
        (specialized_call_kw_bound_method s) (generic_call_kw s).
  Proof.
    intros s Hsound Hguard.
    unfold relaxed_guard in Hguard.
    apply andb_true_iff in Hguard as [Hbound Hrecursion].
    apply call_kw_bound_method_refinement_in_safe_region; assumption.
  Qed.

  Definition strict_extension_witness : KwState :=
    {| kw_stack :=
         [VNull; VExactBoundMethod recursion_counterexample_function 23];
       kw_ip := 5;
       kw_exc := None;
       kw_events := [];
       kw_oparg := 0;
       kw_names := [];
       kw_cached_function_version := 7;
       kw_pep523_hooked := false;
       kw_recursion_remaining := 1;
       kw_generic_external_completion := CallReturned 19;
       kw_raw_external_completion := CallReturned 19;
       kw_periodic_exception := None |}.

  Theorem relaxation_strictly_extends_repaired_guard :
    relaxed_guard strict_extension_witness = true /\
    guard_call_kw_bound_method_guarded strict_extension_witness = false.
  Proof. split; reflexivity. Qed.
End GuardRepairMutation_652cbf1ac36fd3b91c81.

Print Assumptions GuardRepairMutation_652cbf1ac36fd3b91c81.repaired_guard_safe_relaxation.
