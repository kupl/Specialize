From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallKw.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_03dcab1724b2eb45d34d.
  Import CPythonCallPyExactArgs.
  Import CPythonCallKw.

  Definition mutation_identity : string := "03dcab1724b2eb45d34d5a639974ad0543635314f43f11f0ec3e3243a423c830".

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
End GuardRepairMutation_03dcab1724b2eb45d34d.

Print Assumptions GuardRepairMutation_03dcab1724b2eb45d34d.repaired_guard_safe_relaxation.
