From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrMethod.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_616922e459e6cb4c4b0e.
  Import CPythonLoadAttrMethod.

  Definition mutation_identity : string := "616922e459e6cb4c4b0ebd7b829c8a4e8679b9565152f194a27b21c5a9f4b9ed".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_inline_values_valid := true;
       owner_keys_version := 8;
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
          (expected_type_version cache) && owner_inline_values_valid object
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
End GuardMutation_616922e459e6cb4c4b0e.

Print Assumptions GuardMutation_616922e459e6cb4c4b0e.guard_necessary.
