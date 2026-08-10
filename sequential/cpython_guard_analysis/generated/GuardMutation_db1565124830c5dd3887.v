From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrModule.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_db1565124830c5dd3887.
  Import CPythonLoadAttrModule.

  Definition mutation_identity : string := "db1565124830c5dd38878316ebe567b740f0ba93bcb85ac1e6759aadc7e3dbf3".
  Definition witness_dict : module_dict :=
    {| dict_keys_version := 7;
       dict_entries := [(1, None)] |}.
  Definition witness_owner : owner :=
    {| owner_module_getattro := true;
       owner_dict := Some witness_dict;
       owner_generic_behavior := LookupModuleGetattr 99 |}.
  Definition witness_cache : Cache :=
    {| expected_keys_version := 7; cached_index := 0 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       queried_name := 1 |}.

  Definition indexed_present (cache : Cache) (dict : module_dict) : bool :=
    match indexed_result (cached_index cache) (dict_entries dict) with
    | Some _ => true
    | None => false
    end.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        match owner_dict object with
        | Some dict => owner_module_getattro object &&
        Nat.eqb (dict_keys_version dict) (expected_keys_version cache)
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match owner_dict object with
          | Some dict =>
              match indexed_result (cached_index cache) (dict_entries dict) with
              | Some (_, result) => finish s rest result
              | None => raise_without_pop s EInternalInvariant
              end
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
End GuardMutation_db1565124830c5dd3887.

Print Assumptions GuardMutation_db1565124830c5dd3887.guard_necessary.
