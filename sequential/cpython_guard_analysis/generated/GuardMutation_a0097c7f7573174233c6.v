From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a0097c7f7573174233c6.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "a0097c7f7573174233c6970037fee9fa8dd22c7cace0d0f67e6b0bb0f7545ff9".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveGlobalsExactness LoadBuiltin builtin_globals_subclass_cache builtin_globals_subclass_state = true /\
    guard_load_global LoadBuiltin builtin_globals_subclass_cache builtin_globals_subclass_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsExactness LoadBuiltin builtin_globals_subclass_cache builtin_globals_subclass_state)
        (generic_load_global builtin_globals_subclass_state).
  Proof.
    pose proof builtin_globals_exactness_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_a0097c7f7573174233c6.

Print Assumptions GuardMutation_a0097c7f7573174233c6.guard_necessary.
