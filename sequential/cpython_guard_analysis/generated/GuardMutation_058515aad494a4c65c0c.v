From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_058515aad494a4c65c0c.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "058515aad494a4c65c0c96323dc4c6546bc08ce6ff60b96c5e3a83d98539a792".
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
End GuardMutation_058515aad494a4c65c0c.

Print Assumptions GuardMutation_058515aad494a4c65c0c.guard_necessary.
