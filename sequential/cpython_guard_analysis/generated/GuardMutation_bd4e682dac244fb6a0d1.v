From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_bd4e682dac244fb6a0d1.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "bd4e682dac244fb6a0d1fd5a90865035a6ae3b2067d2fafd4df722e2b1c8297f".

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
End GuardMutation_bd4e682dac244fb6a0d1.

Print Assumptions GuardMutation_bd4e682dac244fb6a0d1.guard_necessary.
