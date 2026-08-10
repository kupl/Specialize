From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_4532a481cdb44dc1761d.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "4532a481cdb44dc1761db61bb47bff0ac47701aa878be2266b3b2a334950a0b6".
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
End GuardMutation_4532a481cdb44dc1761d.

Print Assumptions GuardMutation_4532a481cdb44dc1761d.guard_necessary.
