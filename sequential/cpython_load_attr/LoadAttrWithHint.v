From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** GIL-profile logical model for CPython 3.15's [LOAD_ATTR_WITH_HINT]. *)
Module CPythonLoadAttrWithHint.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type := EDescriptorCall | EUserGetAttribute.

  Definition dict_entry : Type := (nat * option nat)%type.

  Fixpoint lookup_key (name : nat) (entries : list dict_entry) : option nat :=
    match entries with
    | [] => None
    | (key, value) :: rest =>
        if Nat.eqb key name then value else lookup_key name rest
    end.

  Inductive lookup_behavior : Type :=
  | LookupInstanceDict
  | LookupDescriptor (result : nat)
  | LookupUserCode (result : nat)
  | LookupMissing.

  Record owner : Type := {
    owner_type_version : nat;
    owner_managed_dict : option (list dict_entry);
    owner_dict_keys_unicode : bool;
    owner_generic_behavior : lookup_behavior;
  }.

  Inductive value : Type :=
  | VOwner (object : owner)
  | VResult (payload : nat)
  | VNull.

  Record Cache : Type := {
    expected_type_version : nat;
    cached_hint : nat;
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
        | LookupInstanceDict =>
            match owner_managed_dict object with
            | Some entries =>
                match lookup_key (queried_name s) entries with
                | Some result => finish s rest result
                | None => raise_without_pop s EAttributeError
                end
            | None => raise_without_pop s EAttributeError
            end
        | LookupDescriptor result =>
            finish_with_event s rest result EDescriptorCall
        | LookupUserCode result =>
            finish_with_event s rest result EUserGetAttribute
        | LookupMissing => raise_without_pop s EAttributeError
        end
    | _ :: _ => raise_without_pop s EAttributeError
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition hint_result
      (name hint : nat) (entries : list dict_entry) : option nat :=
    match nth_error entries hint with
    | Some (key, Some result) => if Nat.eqb key name then Some result else None
    | _ => None
    end.

  Definition guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (expected_type_version cache) &&
        match owner_managed_dict object with
        | Some entries =>
            Nat.ltb (cached_hint cache) (length entries) &&
            (owner_dict_keys_unicode object &&
             match hint_result (queried_name s) (cached_hint cache) entries with
             | Some _ => true
             | None => false
             end)
        | None => false
        end
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest entries result,
      stack s = VOwner object :: rest /\
      owner_type_version object = expected_type_version cache /\
      owner_managed_dict object = Some entries /\
      owner_dict_keys_unicode object = true /\
      nth_error entries (cached_hint cache) =
        Some (queried_name s, Some result).

  Lemma hint_result_some :
    forall name hint entries result,
      hint_result name hint entries = Some result ->
      nth_error entries hint = Some (name, Some result).
  Proof.
    intros name hint entries result Hhint.
    unfold hint_result in Hhint.
    destruct (nth_error entries hint) as [[key [value|]]|] eqn:Hnth;
      try discriminate.
    destruct (Nat.eqb key name) eqn:Heq; try discriminate.
    inversion Hhint; subst value.
    apply Nat.eqb_eq in Heq. subst key. reflexivity.
  Qed.

  Lemma unique_hint_lookup :
    forall entries hint name result,
      NoDup (map fst entries) ->
      nth_error entries hint = Some (name, Some result) ->
      lookup_key name entries = Some result.
  Proof.
    induction entries as [|[key value] rest IH]; intros [|hint] name result Hnodup Hnth;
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
      apply IH with (hint := hint); assumption.
  Qed.

  Definition routing_contract (cache : Cache) (s : State) : Prop :=
    forall object rest,
      stack s = VOwner object :: rest ->
      owner_type_version object = expected_type_version cache ->
      owner_generic_behavior object = LookupInstanceDict.

  Definition dict_uniqueness (s : State) : Prop :=
    forall object rest entries,
      stack s = VOwner object :: rest ->
      owner_managed_dict object = Some entries ->
      NoDup (map fst entries).

  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    routing_contract cache s /\ dict_uniqueness s.

  Definition deopt (s : State) : State := s.

  Definition specialized (cache : Cache) (s : State) : Outcome :=
    if guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match owner_managed_dict object with
          | Some entries =>
              match hint_result (queried_name s) (cached_hint cache) entries with
              | Some result => finish s rest result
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

  Theorem guard_sufficient :
    forall cache s,
      guard cache s = true -> fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace name] Hguard.
    destruct stk as [|v rest]; [discriminate|].
    destruct v as [object|result|]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Hversion Hhint].
    apply Nat.eqb_eq in Hversion.
    destruct (owner_managed_dict object) as [entries|] eqn:Hdict;
      try discriminate.
    apply andb_true_iff in Hhint as [Hbounds Hkind_hint].
    apply andb_true_iff in Hkind_hint as [Hunicode Hhint].
    destruct (hint_result name (cached_hint cache) entries)
      as [result|] eqn:Hresult.
    - exists object, rest, entries, result.
      split; [reflexivity|].
      split; [exact Hversion|].
      split; [exact Hdict|].
      split; [exact Hunicode|].
      apply hint_result_some. exact Hresult.
    - simpl in Hhint. rewrite Hresult in Hhint. discriminate.
  Qed.

  Theorem guarded_refinement :
    forall cache s,
      cache_sound cache s ->
      guard cache s = true ->
      contextual_refinement (specialized cache s) (generic_load_attr s).
  Proof.
    intros cache s [Hrouting Hunique] Hguard.
    destruct (guard_sufficient cache s Hguard)
      as (object & rest & entries & result & Hstack & Hversion & Hdict &
          Hunicode & Hnth).
    pose proof (Hrouting object rest Hstack Hversion) as Hlookup.
    pose proof (Hunique object rest entries Hstack Hdict) as Hnodup.
    pose proof (unique_hint_lookup entries (cached_hint cache)
      (queried_name s) result Hnodup Hnth) as Hgeneric.
    unfold contextual_refinement, specialized.
    rewrite Hguard, Hstack, Hdict.
    unfold hint_result. rewrite Hnth, Nat.eqb_refl.
    unfold generic_load_attr. rewrite Hstack, Hlookup, Hdict, Hgeneric.
    reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall cache s,
      guard cache s = false ->
      contextual_refinement (generic_load_attr (deopt s)) (generic_load_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    match specialized cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s -> dispatch cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound.
    destruct (guard cache s) eqn:Hguard.
    - unfold dispatch.
      pose proof (guarded_refinement cache s Hsound Hguard) as Heq.
      unfold contextual_refinement in Heq. rewrite Heq.
      unfold generic_load_attr.
      destruct (stack s) as [|v rest]; [reflexivity|].
      destruct v as [object|result|]; try reflexivity.
      destruct (owner_generic_behavior object); try reflexivity.
      destruct (owner_managed_dict object) as [entries|]; try reflexivity.
      destruct (lookup_key (queried_name s) entries); reflexivity.
    - unfold dispatch, specialized. rewrite Hguard. reflexivity.
  Qed.
End CPythonLoadAttrWithHint.

Print Assumptions CPythonLoadAttrWithHint.unique_hint_lookup.
Print Assumptions CPythonLoadAttrWithHint.guard_sufficient.
Print Assumptions CPythonLoadAttrWithHint.guarded_refinement.
Print Assumptions CPythonLoadAttrWithHint.deopt_preservation.
Print Assumptions CPythonLoadAttrWithHint.dispatch_matches_generic.
