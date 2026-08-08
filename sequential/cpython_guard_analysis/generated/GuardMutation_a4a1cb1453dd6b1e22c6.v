From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrSlot.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a4a1cb1453dd6b1e22c6.
  Import CPythonLoadAttrSlot.

  Definition mutation_identity : string := "a4a1cb1453dd6b1e22c6ef1745cfb78d807201ca940b4bb12793dc04cf4a5275".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_memory := fun offset =>
         if Nat.eqb offset 3 then None else None;
       owner_generic_behavior := LookupMissing |}.
  Definition witness_cache : Cache :=
    {| expected_type_version := 7; cached_offset := 3 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0;
       exc := None; events := [] |}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => Nat.eqb (owner_type_version object)
          (expected_type_version cache)
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_slot_read cache object with
          | Some result => finish s rest result
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\
    guard witness_cache witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_load_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_a4a1cb1453dd6b1e22c6.

Print Assumptions GuardMutation_a4a1cb1453dd6b1e22c6.guard_necessary.
