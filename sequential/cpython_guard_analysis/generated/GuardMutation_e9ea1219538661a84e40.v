From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_e9ea1219538661a84e40.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "e9ea1219538661a84e4007cc8b572bb60f10c16699ca55c0825056114f593c81".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveGlobalsExactness LoadModule module_subclass_cache module_subclass_state = true /\
    guard_load_global LoadModule module_subclass_cache module_subclass_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsExactness LoadModule module_subclass_cache module_subclass_state)
        (generic_load_global module_subclass_state).
  Proof.
    pose proof module_exactness_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_e9ea1219538661a84e40.

Print Assumptions GuardMutation_e9ea1219538661a84e40.guard_necessary.
