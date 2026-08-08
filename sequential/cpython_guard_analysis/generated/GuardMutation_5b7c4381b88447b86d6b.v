From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrWithHint.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5b7c4381b88447b86d6b.
  Import CPythonLoadAttrWithHint.

  Definition mutation_identity : string := "5b7c4381b88447b86d6be3a2c43d0e01d8e340a3b26e04cd1eb1bf3232a6cce3".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_managed_dict := Some [(1, None)];
       owner_dict_keys_unicode := true;
       owner_generic_behavior := LookupUserCode 99 |}.
  Definition witness_cache : Cache :=
    {| expected_type_version := 7; cached_hint := 0 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       queried_name := 1 |}.

  Definition mutated_lookup
      (cache : Cache) (s : State) (object : owner)
      (entries : list dict_entry) : option nat :=
    match nth_error entries (cached_hint cache) with
    | Some (_, Some result) => Some result
    | _ => None
    end.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        match owner_managed_dict object with
        | Some entries => Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        (Nat.ltb (cached_hint cache) (List.length entries) &&
         (owner_dict_keys_unicode object &&
          match nth_error entries (cached_hint cache) with
          | Some (key, _) => Nat.eqb key (queried_name s)
          | None => false
          end))
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (cache : Cache) (s : State) : Outcome :=
    if mutated_guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match owner_managed_dict object with
          | Some entries =>
              match mutated_lookup cache s object entries with
              | Some result => finish s rest result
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
End GuardMutation_5b7c4381b88447b86d6b.

Print Assumptions GuardMutation_5b7c4381b88447b86d6b.guard_necessary.
