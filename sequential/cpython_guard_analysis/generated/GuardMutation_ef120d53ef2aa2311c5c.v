From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ef120d53ef2aa2311c5c.
  Import CPythonLoadAttrClass.

  Definition mutation_identity : string := "ef120d53ef2aa2311c5cd644a4e65475f971eb5abac2b79ed633e0a5e2e2bdab".
  Definition witness_object : class_object :=
    {| class_version := 8;
       metaclass_version := 11;
       class_generic_behavior := LookupClassDynamic 99 |}.
  Definition witness_cache : Cache :=
    {| cache_kind := ClassImmutableMetaclass;
       expected_class_version := 7;
       expected_meta_version := 11;
       cached_descriptor := 42 |}.
  Definition witness_state : State :=
    {| stack := [VClass witness_object]; ip := 0;
       exc := None; events := [] |}.

  (** Removing only the class-version equality leaves the exact-class check
      and, for the versioned-metaclass variant, the metaclass-version check. *)
  Definition mutated_guard : bool :=
    metaclass_guard witness_cache witness_object.
  Definition mutated_specialized : Outcome :=
    finish_cached witness_state [] (cached_descriptor witness_cache).

  Theorem guard_necessary :
    mutated_guard = true /\
    guard witness_cache witness_state = false /\
    ~ contextual_refinement mutated_specialized
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_ef120d53ef2aa2311c5c.

Print Assumptions GuardMutation_ef120d53ef2aa2311c5c.guard_necessary.
