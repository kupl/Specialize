From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_982dd2df1314bf0fd795.
  Import CPythonLoadAttr.

  Definition mutation_identity : string := "982dd2df1314bf0fd795be1ce2e7899dd0c1db5dd45434d19032e2f2c9a6bb2e".
  Definition witness_owner : owner :=
    {| owner_type_version := 8;
       owner_inline_values_valid := true;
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
        owner_inline_values_valid object &&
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
End GuardMutation_982dd2df1314bf0fd795.

Print Assumptions GuardMutation_982dd2df1314bf0fd795.guard_necessary.
