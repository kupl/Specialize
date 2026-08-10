From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8ba444388c1fc35273b7.
  Import CPythonStoreAttr.

  Definition mutation_identity : string := "8ba444388c1fc35273b7250f946c0aa264b645a5831fae3cbd88c2696c7905d5".
  Definition witness_owner : owner :=
    {| owner_type_version := 8;
       owner_memory := fun offset => if Nat.eqb offset 3 then Some (VData 1) else None;
       owner_store_behavior := StoreDescriptor;
       owner_lock_available := true;
       owner_dict_materialized := false;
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
            (negb (owner_dict_materialized object) &&
             owner_inline_values_valid object)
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
End GuardMutation_8ba444388c1fc35273b7.

Print Assumptions GuardMutation_8ba444388c1fc35273b7.guard_necessary.
