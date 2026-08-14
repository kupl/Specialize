From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs CallEx.

Import ListNotations.
Open Scope string_scope.

Module GuardRepairMutation_07e311e875f7a837bc2f.
  Import CPythonCallPyExactArgs.
  Import CPythonCallEx.

  Definition mutation_identity : string := "07e311e875f7a837bc2f416a8714c64e423622171bd0c1924890cf8d28d3d0eb".

  Definition relaxed_guard (s : ExState) : bool :=
    guard_call_ex_py s && Nat.ltb 0 (ex_recursion_remaining s).

  Theorem repaired_guard_safe_relaxation :
    forall s,
      ex_frame_contract s ->
      relaxed_guard s = true ->
      contextual_refinement
        (specialized_call_ex_py s) (generic_call_ex s).
  Proof.
    intros s Hcontract Hguard.
    unfold relaxed_guard in Hguard.
    apply andb_true_iff in Hguard as [Hcall Hrecursion].
    apply call_ex_py_refinement_in_safe_region; assumption.
  Qed.

  Definition strict_extension_witness : ExState :=
    {| ex_stack :=
         [VNull; VOther 4; VNull;
          VExactFunction ex_recursion_counterexample_function];
       ex_ip := 11;
       ex_exc := None;
       ex_events := [];
       ex_arguments := [];
       ex_callargs_exact_tuple := true;
       ex_tuple_conversion_error := None;
       ex_kwargs_exact_dict := true;
       ex_pep523_hooked := false;
       ex_recursion_remaining := 1;
       ex_generic_external_completion := CallReturned 29;
       ex_direct_external_completion := CallReturned 29;
       ex_periodic_exception := None |}.

  Theorem relaxation_strictly_extends_repaired_guard :
    relaxed_guard strict_extension_witness = true /\
    guard_call_ex_py_guarded strict_extension_witness = false.
  Proof. split; reflexivity. Qed.
End GuardRepairMutation_07e311e875f7a837bc2f.

Print Assumptions GuardRepairMutation_07e311e875f7a837bc2f.repaired_guard_safe_relaxation.
