From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrWithHint.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_654824aacd0f1b300332.
  Import CPythonLoadAttrWithHint.

  Definition mutation_identity : string := "654824aacd0f1b300332c0b1117c4088294a4f4e9b2e0d9a6b916afaf43833da".
  Definition witness_owner : owner :=
    {| owner_type_version := 8;
       owner_managed_dict := Some [(1, Some 42)];
       owner_dict_keys_unicode := true;
       owner_generic_behavior := LookupDescriptor 99 |}.
  Definition witness_cache : Cache :=
    {| expected_type_version := 7; cached_hint := 0 |}.
  Definition witness_state : State :=
    {| stack := [VOwner witness_owner]; ip := 0; exc := None; events := [];
       queried_name := 1 |}.

  Definition mutated_lookup
      (cache : Cache) (s : State) (object : owner)
      (entries : list dict_entry) : option nat :=
    hint_result (queried_name s)
              (cached_hint cache) entries.

  Definition mutated_guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        match owner_managed_dict object with
        | Some entries => Nat.ltb (cached_hint cache) (List.length entries) &&
        (owner_dict_keys_unicode object &&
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
End GuardMutation_654824aacd0f1b300332.

Print Assumptions GuardMutation_654824aacd0f1b300332.guard_necessary.
