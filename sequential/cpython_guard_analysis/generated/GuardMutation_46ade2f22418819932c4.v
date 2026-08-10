From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_46ade2f22418819932c4.
  Import CPythonToBool.

  Definition mutation_identity : string := "46ade2f22418819932c4a93bf7f9fdbfdd7a09c25be6467dda5f5bc706e619be".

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
End GuardMutation_46ade2f22418819932c4.

Print Assumptions GuardMutation_46ade2f22418819932c4.guard_necessary.
