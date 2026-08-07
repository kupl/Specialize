From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** GIL-profile logical model of CPython 3.15's [LOAD_ATTR_MODULE].  The
    dictionary keys-version/index invariant is exposed explicitly: it is the
    semantic fact that connects the cached raw entry read to generic lookup. *)
Module CPythonLoadAttrModule.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type := EModuleGetattr | EUserGetattro.

  Definition dict_entry : Type := (nat * option nat)%type.

  Fixpoint lookup_key (name : nat) (entries : list dict_entry) : option nat :=
    match entries with
    | [] => None
    | (key, value) :: rest =>
        if Nat.eqb key name then value else lookup_key name rest
    end.

  Record module_dict : Type := {
    dict_keys_version : nat;
    dict_entries : list dict_entry;
  }.

  Inductive lookup_behavior : Type :=
  | LookupModuleDict
  | LookupModuleGetattr (result : nat)
  | LookupUserGetattro (result : nat)
  | LookupMissing.

  Record owner : Type := {
    owner_module_getattro : bool;
    owner_dict : option module_dict;
    owner_generic_behavior : lookup_behavior;
  }.

  Inductive value : Type :=
  | VOwner (object : owner)
  | VResult (payload : nat)
  | VNull.

  Record Cache : Type := {
    expected_keys_version : nat;
    cached_index : nat;
  }.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
    queried_name : nat;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition finish (s : State) (rest : list value) (result : nat) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s); exc := None; events := events s;
              queried_name := queried_name s |}.

  Definition finish_with_event
      (s : State) (rest : list value) (result : nat) (ev : event) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s); exc := None; events := events s ++ [ev];
              queried_name := queried_name s |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s; ip := ip s; exc := Some e;
              events := events s; queried_name := queried_name s |}.

  Definition generic_load_attr (s : State) : Outcome :=
    match stack s with
    | VOwner object :: rest =>
        match owner_generic_behavior object with
        | LookupModuleDict =>
            match owner_dict object with
            | Some dict =>
                match lookup_key (queried_name s) (dict_entries dict) with
                | Some result => finish s rest result
                | None => raise_without_pop s EAttributeError
                end
            | None => raise_without_pop s EAttributeError
            end
        | LookupModuleGetattr result =>
            finish_with_event s rest result EModuleGetattr
        | LookupUserGetattro result =>
            finish_with_event s rest result EUserGetattro
        | LookupMissing => raise_without_pop s EAttributeError
        end
    | _ :: _ => raise_without_pop s EAttributeError
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition indexed_result
      (index : nat) (entries : list dict_entry) : option (nat * nat) :=
    match nth_error entries index with
    | Some (key, Some result) => Some (key, result)
    | _ => None
    end.

  Definition guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        owner_module_getattro object &&
        match owner_dict object with
        | Some dict =>
            Nat.eqb (dict_keys_version dict) (expected_keys_version cache) &&
            match indexed_result (cached_index cache) (dict_entries dict) with
            | Some _ => true
            | None => false
            end
        | None => false
        end
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest dict key result,
      stack s = VOwner object :: rest /\
      owner_module_getattro object = true /\
      owner_dict object = Some dict /\
      dict_keys_version dict = expected_keys_version cache /\
      nth_error (dict_entries dict) (cached_index cache) =
        Some (key, Some result).

  Definition routing_contract (cache : Cache) (s : State) : Prop :=
    forall object rest,
      stack s = VOwner object :: rest ->
      owner_module_getattro object = true ->
      owner_generic_behavior object = LookupModuleDict.

  Definition keys_version_index_contract (cache : Cache) (s : State) : Prop :=
    forall object rest dict key result,
      stack s = VOwner object :: rest ->
      owner_dict object = Some dict ->
      dict_keys_version dict = expected_keys_version cache ->
      nth_error (dict_entries dict) (cached_index cache) =
        Some (key, Some result) ->
      key = queried_name s.

  Definition dict_uniqueness (s : State) : Prop :=
    forall object rest dict,
      stack s = VOwner object :: rest ->
      owner_dict object = Some dict ->
      NoDup (map fst (dict_entries dict)).

  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    routing_contract cache s /\
    keys_version_index_contract cache s /\
    dict_uniqueness s.

  Definition deopt (s : State) : State := s.

  Definition specialized (cache : Cache) (s : State) : Outcome :=
    if guard cache s then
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

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Lemma indexed_result_some :
    forall index entries key result,
      indexed_result index entries = Some (key, result) ->
      nth_error entries index = Some (key, Some result).
  Proof.
    intros index entries key result Hresult.
    unfold indexed_result in Hresult.
    destruct (nth_error entries index) as [[found [value|]]|] eqn:Hnth;
      try discriminate.
    inversion Hresult; subst found value. reflexivity.
  Qed.

  Lemma unique_index_lookup :
    forall entries index name result,
      NoDup (map fst entries) ->
      nth_error entries index = Some (name, Some result) ->
      lookup_key name entries = Some result.
  Proof.
    induction entries as [|[key value] rest IH]; intros [|index] name result Hnodup Hnth;
      simpl in Hnth; try discriminate.
    - inversion Hnth; subst key value.
      simpl. rewrite Nat.eqb_refl. reflexivity.
    - inversion Hnodup as [|? ? Hnotin Htail]; subst.
      simpl.
      assert (Hneq : key <> name).
      { intro Heq. subst key. apply Hnotin.
        apply nth_error_In in Hnth.
        change (In (fst (name, Some result)) (map fst rest)).
        apply in_map. exact Hnth. }
      apply Nat.eqb_neq in Hneq. rewrite Hneq.
      apply IH with (index := index); assumption.
  Qed.

  Theorem guard_sufficient :
    forall cache s,
      guard cache s = true -> fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace name] Hguard.
    destruct stk as [|v rest]; [discriminate|].
    destruct v as [object|result|]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Hgetattro Hdictguard].
    destruct (owner_dict object) as [dict|] eqn:Hdict; try discriminate.
    apply andb_true_iff in Hdictguard as [Hversion Hindex].
    apply Nat.eqb_eq in Hversion.
    destruct (indexed_result (cached_index cache) (dict_entries dict))
      as [[key result]|] eqn:Hresult; try discriminate.
    exists object, rest, dict, key, result.
    repeat split; try assumption; try reflexivity.
    apply indexed_result_some. exact Hresult.
  Qed.

  Theorem guarded_refinement :
    forall cache s,
      cache_sound cache s ->
      guard cache s = true ->
      contextual_refinement (specialized cache s) (generic_load_attr s).
  Proof.
    intros cache s [Hrouting [Hindex_contract Hunique]] Hguard.
    destruct (guard_sufficient cache s Hguard)
      as (object & rest & dict & key & result & Hstack & Hgetattro & Hdict &
          Hversion & Hnth).
    pose proof (Hrouting object rest Hstack Hgetattro) as Hlookup.
    pose proof (Hindex_contract object rest dict key result Hstack Hdict
      Hversion Hnth) as Hkey.
    subst key.
    pose proof (Hunique object rest dict Hstack Hdict) as Hnodup.
    pose proof (unique_index_lookup (dict_entries dict) (cached_index cache)
      (queried_name s) result Hnodup Hnth) as Hgeneric.
    unfold contextual_refinement, specialized.
    rewrite Hguard, Hstack, Hdict.
    unfold indexed_result. rewrite Hnth.
    unfold generic_load_attr. rewrite Hstack, Hlookup, Hdict, Hgeneric.
    reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall cache s,
      guard cache s = false ->
      contextual_refinement (generic_load_attr (deopt s)) (generic_load_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    if guard cache s then specialized cache s else generic_load_attr s.

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s -> dispatch cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound. unfold dispatch.
    destruct (guard cache s) eqn:Hguard; [|reflexivity].
    apply guarded_refinement; assumption.
  Qed.
End CPythonLoadAttrModule.

Print Assumptions CPythonLoadAttrModule.unique_index_lookup.
Print Assumptions CPythonLoadAttrModule.guard_sufficient.
Print Assumptions CPythonLoadAttrModule.guarded_refinement.
Print Assumptions CPythonLoadAttrModule.deopt_preservation.
Print Assumptions CPythonLoadAttrModule.dispatch_matches_generic.
