From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_88bc125f54b2e15c9f3d.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "88bc125f54b2e15c9f3dc7b6d87179e7815621f4fc9de369aae125bd2a0cdf82".
  Definition witness_cache : Cache :=
    {| cache_kind := ClassImmutableMetaclass;
       expected_class_version := 7;
       expected_meta_version := 11;
       cached_descriptor := 42 |}.
  Definition witness_state : State :=
    {| stack := [VOther]; ip := 0; exc := None; events := [] |}.

  (** Once [PyType_Check(owner)] is deleted, the following cache operations
      are outside their [PyTypeObject] physical precondition.  We expose that
      unchecked projection as an internal-invariant outcome rather than
      executing an invalid C cast. *)
  Definition mutated_guard : bool := true.
  Definition mutated_specialized : Outcome :=
    raise_without_pop witness_state EInternalInvariant.

  Theorem guard_necessary :
    mutated_guard = true /\
    guard witness_cache witness_state = false /\
    ~ contextual_refinement mutated_specialized
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_88bc125f54b2e15c9f3d.

Print Assumptions GuardMutation_88bc125f54b2e15c9f3d.guard_necessary.
