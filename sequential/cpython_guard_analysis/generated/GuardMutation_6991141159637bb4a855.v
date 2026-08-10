From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrWithHint.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_6991141159637bb4a855.
  Import CPythonLoadAttrWithHint.

  Definition mutation_identity : string := "6991141159637bb4a855bd4a229ebbaa81bd649460002dc68f66295656b37bf6".
  Definition witness_owner : owner :=
    {| owner_type_version := 7;
       owner_managed_dict := Some [(1, Some 99)];
       owner_dict_keys_unicode := false;
       owner_generic_behavior := LookupInstanceDict |}.
  Definition witness_cache : Cache :=
    {| expected_type_version := 7; cached_hint := 0 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       queried_name := 1 |}.

  Definition mutated_lookup
      (cache : Cache) (s : State) (object : owner)
      (entries : list dict_entry) : option nat :=
    if owner_dict_keys_unicode object then
      hint_result (queried_name s) (cached_hint cache) entries
    else Some 42.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        match owner_managed_dict object with
        | Some entries => Nat.eqb (owner_type_version object)
          (expected_type_version cache) &&
        (Nat.ltb (cached_hint cache) (List.length entries) &&
         match mutated_lookup cache s object entries with
         | Some _ => true
         | None => false
         end)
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
End GuardMutation_6991141159637bb4a855.

Print Assumptions GuardMutation_6991141159637bb4a855.guard_necessary.
