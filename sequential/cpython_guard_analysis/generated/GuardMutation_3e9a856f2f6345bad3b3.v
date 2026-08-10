From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_3e9a856f2f6345bad3b3.
  Import CPythonToBool.

  Definition mutation_identity : string := "3e9a856f2f6345bad3b305629c3fce014fc53d7b815c193a0bfc1393fc69e154".

  Theorem guard_necessary :
    guard_always_true_without_version stale_truth_state = true /\
    guard_always_true stale_truth_cache stale_truth_state = false /\
    ~ contextual_refinement
        (specialized_always_true_without_version stale_truth_state)
        (generic_to_bool stale_truth_state).
  Proof.
    pose proof always_true_version_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_3e9a856f2f6345bad3b3.

Print Assumptions GuardMutation_3e9a856f2f6345bad3b3.guard_necessary.
