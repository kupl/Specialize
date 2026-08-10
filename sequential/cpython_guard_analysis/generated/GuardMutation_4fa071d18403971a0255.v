From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_4fa071d18403971a0255.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "4fa071d18403971a0255522b56b964ea377355b7e21aa881a5b1e70dae3cf4d3".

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
End GuardMutation_4fa071d18403971a0255.

Print Assumptions GuardMutation_4fa071d18403971a0255.guard_necessary.
