From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_54b370ac4e38c1d4ba8a.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "54b370ac4e38c1d4ba8a883a6b0186c6c460c3475d37a5fc059d4c110dd4b653".
  Definition witness_object : class_object :=
    {| class_version := 7;
       metaclass_version := 12;
       class_generic_behavior := LookupMetaclassDescriptor 99 |}.
  Definition witness_cache : Cache :=
    {| cache_kind := ClassWithMetaclassCheck;
       expected_class_version := 7;
       expected_meta_version := 11;
       cached_descriptor := 42 |}.
  Definition witness_state : State :=
    {| stack := [VClass witness_object]; ip := 0;
       exc := None; events := [] |}.
  Definition mutated_guard : bool :=
    Nat.eqb (class_version witness_object)
      (expected_class_version witness_cache).
  Definition mutated_specialized : Outcome :=
    finish_cached witness_state [] (cached_descriptor witness_cache).

  Theorem guard_necessary :
    mutated_guard = true /\
    guard witness_cache witness_state = false /\
    ~ contextual_refinement mutated_specialized
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_54b370ac4e38c1d4ba8a.

Print Assumptions GuardMutation_54b370ac4e38c1d4ba8a.guard_necessary.
