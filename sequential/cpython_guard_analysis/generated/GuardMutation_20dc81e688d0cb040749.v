From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_20dc81e688d0cb040749.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "20dc81e688d0cb040749e226702f9ad4d8a5d2924e840f591e24c966024896a7".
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
End GuardMutation_20dc81e688d0cb040749.

Print Assumptions GuardMutation_20dc81e688d0cb040749.guard_necessary.
