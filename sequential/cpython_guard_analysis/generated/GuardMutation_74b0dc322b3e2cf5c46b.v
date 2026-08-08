From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_74b0dc322b3e2cf5c46b.
  Import CPythonStoreAttr.

  Definition mutation_identity : string := "74b0dc322b3e2cf5c46bcd52ee33891786006c5542c69d8925dfecdba890004b".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_memory := fun _ => None;
       owner_store_behavior := StoreManagedDict 3;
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
        | Some object => Nat.eqb (owner_type_version object)
              (expected_type_version cache) &&
            (owner_dict_materialized object &&
             (owner_dict_lock_available object &&
              (owner_hint_usable object (cached_offset cache) &&
               owner_hint_name_matches object (cached_offset cache))))
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwnerRef owner_id :: new_value :: rest =>
          match heap s owner_id with
          | Some object => match owner_memory object (cached_offset cache) with
              | Some _ => trusted_with_hint_write
                  cache s rest owner_id object new_value
              | None => raise_without_pop s EInternalInvariant
              end
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_cache witness_state = true /\
    guard_with_hint witness_cache witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_cache witness_state)
        (generic_store_attr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_74b0dc322b3e2cf5c46b.

Print Assumptions GuardMutation_74b0dc322b3e2cf5c46b.guard_necessary.
