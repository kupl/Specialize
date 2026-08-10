From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_1996989dd64d7a819f74.
  Import CPythonLoadAttr.

  Definition mutation_identity : string := "1996989dd64d7a819f74f99b8dd4621eb763cc6ffd3de036452ce9cebf6a3603".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_inline_values_valid := true;
       owner_slot := fun offset =>
         if Nat.eqb offset 3 then None else None;
       owner_generic_behavior := LookupMissing |}.
  Definition witness_cache : Cache :=
    {| expected_type_version := 7; cached_offset := 3 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0;
       exc := None; events := [] |}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        owner_inline_values_valid object
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_load_instance_value cache object with
          | Some result => finish s rest result
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\
    guard_load_attr witness_cache witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_1996989dd64d7a819f74.

Print Assumptions GuardMutation_1996989dd64d7a819f74.guard_necessary.
