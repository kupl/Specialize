From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrMethod.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_12abf33e8ca5ae46c142.
  Import CPythonLoadAttrMethod.

  Definition mutation_identity : string := "12abf33e8ca5ae46c142f8a500e6a13eaba61e7128c7f0df5d13432027cadd44".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_inline_values_valid := false;
       owner_keys_version := 7;
       owner_dict_present_at := fun _ => false;
       owner_generic_behavior := LookupInstance 99 |}.
  Definition witness_cache : Cache :=
    {| cache_kind := NondescriptorWithValues;
       expected_type_version := 7;
       expected_keys_version := 7;
       cached_dict_offset := 3;
       cached_descriptor := 42 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0;
       exc := None; events := [] |}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        Nat.eqb (owner_keys_version object) (expected_keys_version cache)
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          finish_cached (cache_kind cache) s object rest
            (trusted_cached_descriptor cache)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\
    guard witness_cache witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr (cache_kind witness_cache) witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_12abf33e8ca5ae46c142.

Print Assumptions GuardMutation_12abf33e8ca5ae46c142.guard_necessary.
