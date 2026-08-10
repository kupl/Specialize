From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_fdf2b4fcdfc3dd4ea1d6.
  Import CPythonToBool.

  Definition mutation_identity : string := "fdf2b4fcdfc3dd4ea1d621f3ad167e1507878e746109ac0aa5ca3421af028819".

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
End GuardMutation_fdf2b4fcdfc3dd4ea1d6.

Print Assumptions GuardMutation_fdf2b4fcdfc3dd4ea1d6.guard_necessary.
