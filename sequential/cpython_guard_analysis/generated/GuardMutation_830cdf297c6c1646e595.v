From Stdlib Require Import List String.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_830cdf297c6c1646e595.
  Import CPythonLoadGlobal.

  Definition mutation_identity : string := "830cdf297c6c1646e595e0f00e6cd75275e237ed81af43582e2c90d51cc1f49b".

  Theorem guard_necessary :
    guard_load_global_weakened RemoveIndexedNonNull LoadModule module_null_cache module_null_state = true /\
    guard_load_global LoadModule module_null_cache module_null_state = false /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveIndexedNonNull LoadModule module_null_cache module_null_state)
        (generic_load_global module_null_state).
  Proof.
    pose proof module_nonnull_guard_is_necessary as
      (_ & Horiginal & Hmutated & Hrefinement).
    repeat split; assumption.
  Qed.
End GuardMutation_830cdf297c6c1646e595.

Print Assumptions GuardMutation_830cdf297c6c1646e595.guard_necessary.
