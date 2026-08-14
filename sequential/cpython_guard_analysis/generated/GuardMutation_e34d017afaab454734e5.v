From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_e34d017afaab454734e5.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "e34d017afaab454734e5997556db8527a76175c3304ba2dc21c35b27945fdff2".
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
End GuardMutation_e34d017afaab454734e5.

Print Assumptions GuardMutation_e34d017afaab454734e5.guard_necessary.
