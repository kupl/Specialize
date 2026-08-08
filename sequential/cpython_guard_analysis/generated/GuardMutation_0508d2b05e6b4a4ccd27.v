From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_0508d2b05e6b4a4ccd27.
  Import CPythonToBool.

  Definition mutation_identity : string := "0508d2b05e6b4a4ccd2768f2c856b66eb6fc8c5202bffba96b95a0cd466b277c".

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
End GuardMutation_0508d2b05e6b4a4ccd27.

Print Assumptions GuardMutation_0508d2b05e6b4a4ccd27.guard_necessary.
