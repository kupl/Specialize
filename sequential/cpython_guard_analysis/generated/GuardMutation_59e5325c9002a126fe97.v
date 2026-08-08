From Stdlib Require Import List String.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_59e5325c9002a126fe97.
  Import CPythonToBool.

  Definition mutation_identity : string := "59e5325c9002a126fe973f48584895f7fdb44f8265ec2d8267945a3073de3d85".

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
End GuardMutation_59e5325c9002a126fe97.

Print Assumptions GuardMutation_59e5325c9002a126fe97.guard_necessary.
