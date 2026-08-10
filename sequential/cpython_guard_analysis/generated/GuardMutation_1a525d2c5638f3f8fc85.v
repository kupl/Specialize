From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_1a525d2c5638f3f8fc85.
  Import CPythonLoadAttr.

  Definition mutation_identity : string := "1a525d2c5638f3f8fc8509f2c71e289c74f1e5f8051d1ce94947e513ef9f612a".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_inline_values_valid := false;
       owner_slot := fun offset =>
         if Nat.eqb offset 3 then Some 11 else None;
       owner_generic_behavior := LookupDescriptor 29 |}.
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
        slot_present (owner_slot object (cached_offset cache))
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
End GuardMutation_1a525d2c5638f3f8fc85.

Print Assumptions GuardMutation_1a525d2c5638f3f8fc85.guard_necessary.
