From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_fc7da843207405b4e4a9.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "fc7da843207405b4e4a93732d266022f5fbf3f7fc60bf47b4f93cd00c8cc0d11".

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
End GuardMutation_fc7da843207405b4e4a9.

Print Assumptions GuardMutation_fc7da843207405b4e4a9.guard_necessary.
