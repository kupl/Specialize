From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrSlot.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c6f18b8e9c097302f334.
  Import CPythonLoadAttrSlot.

  Definition mutation_identity : string := "c6f18b8e9c097302f334079fd82905b976d80e310722cf6c525a0d2be998a8f0".
  Definition witness_owner : owner :=
    {| owner_type_version := 8;
       owner_memory := fun offset =>
         if Nat.eqb offset 3 then Some 11 else None;
       owner_generic_behavior := LookupDescriptor 29 |}.
  Definition witness_cache : Cache :=
    {| expected_type_version := 7; cached_offset := 3 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0;
       exc := None; events := [] |}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ => present (owner_memory object (cached_offset cache))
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
End GuardMutation_c6f18b8e9c097302f334.

Print Assumptions GuardMutation_c6f18b8e9c097302f334.guard_necessary.
