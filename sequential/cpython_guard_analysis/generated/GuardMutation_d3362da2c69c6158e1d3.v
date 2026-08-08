From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_d3362da2c69c6158e1d3.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "d3362da2c69c6158e1d37882bda94f91bc4483661fe8f39c8a6c63c92a105638".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveGlobalsVersion LoadModule module_stale_version_cache module_stale_version_state = true /\
    guard_load_global LoadModule module_stale_version_cache module_stale_version_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsVersion LoadModule module_stale_version_cache module_stale_version_state)
        (generic_load_global module_stale_version_state).
  Proof.
    pose proof module_version_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_d3362da2c69c6158e1d3.

Print Assumptions GuardMutation_d3362da2c69c6158e1d3.guard_necessary.
