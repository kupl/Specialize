From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_407e7c0fe8f4d9dd043d.
  Import CPythonStoreAttr.

  Definition mutation_identity : string := "407e7c0fe8f4d9dd043d940a50d4fc3f86a8fcf399ad50e05bf24843a43de4da".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_memory := fun offset => if Nat.eqb offset 3 then Some (VData 1) else None;
       owner_store_behavior := StoreManagedDict 4;
       owner_lock_available := true;
       owner_dict_materialized := true;
       owner_inline_values_valid := true;
       owner_dict_lock_available := true;
       owner_hint_usable := fun _ => true;
       owner_hint_name_matches := fun _ => true |}.
  Definition witness_cache : Cache :=
    {| expected_type_version := 7; cached_offset := 3 |}.
  Definition witness_state : State :=
    {| stack := [VOwnerRef 1; VData 42]; ip := 0; exc := None;
       heap := fun owner_id =>
         if Nat.eqb owner_id 1 then Some witness_owner else None;
       events := [] |}.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwnerRef owner_id :: _ :: _ =>
        match heap s owner_id with
        | Some object => owner_lock_available object &&
            Nat.eqb (owner_type_version object)
              (expected_type_version cache)
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwnerRef owner_id :: new_value :: rest =>
          match heap s owner_id with
          | Some object => trusted_instance_value_write
                cache s rest owner_id object new_value
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\
    guard_instance_value witness_cache witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_store_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_407e7c0fe8f4d9dd043d.

Print Assumptions GuardMutation_407e7c0fe8f4d9dd043d.guard_necessary.
