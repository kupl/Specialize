From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** GIL-profile logical semantics for CPython 3.15.0b4's
    [LOAD_GLOBAL_MODULE] and [LOAD_GLOBAL_BUILTIN].  The model exposes the
    keys-version/index provenance needed to relate a raw cached entry read to
    the ordered generic globals-then-builtins lookup. *)
Module CPythonLoadGlobal.
  Inductive LoadGlobalKind : Type :=
  | LoadModule
  | LoadBuiltin.

  Definition dict_entry : Type := (nat * option nat)%type.

  Fixpoint lookup_key (name : nat) (entries : list dict_entry) : option nat :=
    match entries with
    | [] => None
    | (key, value) :: rest =>
        if Nat.eqb key name then value else lookup_key name rest
    end.

  Record GlobalDict : Type := {
    dict_exact : bool;
    dict_keys_version : nat;
    dict_entries : list dict_entry;
  }.

  Inductive value : Type :=
  | VResult (payload : nat)
  | VNull.

  Inductive exception : Type :=
  | ENameError
  | EInternalInvariant.

  Record Cache : Type := {
    module_keys_version : nat;
    builtin_keys_version : nat;
    cached_index : nat;
  }.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    globals_dict : GlobalDict;
    builtins_dict : GlobalDict;
    queried_name : nat;
    push_null : bool;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition result_stack (s : State) (result : nat) : list value :=
    if push_null s
    then VResult result :: VNull :: stack s
    else VResult result :: stack s.

  Definition finish (s : State) (result : nat) : Outcome :=
    Normal
      {| stack := result_stack s result;
         ip := S (ip s);
         exc := None;
         globals_dict := globals_dict s;
         builtins_dict := builtins_dict s;
         queried_name := queried_name s;
         push_null := push_null s |}.

  Definition raise_name_error (s : State) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some ENameError;
         globals_dict := globals_dict s;
         builtins_dict := builtins_dict s;
         queried_name := queried_name s;
         push_null := push_null s |}.

  Definition raise_internal (s : State) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some EInternalInvariant;
         globals_dict := globals_dict s;
         builtins_dict := builtins_dict s;
         queried_name := queried_name s;
         push_null := push_null s |}.

  (** [_PyEval_LoadGlobalStackRef] performs the ordered lookup. *)
  Definition generic_load_global (s : State) : Outcome :=
    match lookup_key (queried_name s) (dict_entries (globals_dict s)) with
    | Some result => finish s result
    | None =>
        match lookup_key (queried_name s) (dict_entries (builtins_dict s)) with
        | Some result => finish s result
        | None => raise_name_error s
        end
    end.

  Definition indexed_result
      (index : nat) (entries : list dict_entry) : option (nat * nat) :=
    match nth_error entries index with
    | Some (key, Some result) => Some (key, result)
    | _ => None
    end.

  Definition guard_load_global
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : bool :=
    match kind with
    | LoadModule =>
        dict_exact (globals_dict s) &&
        Nat.eqb (dict_keys_version (globals_dict s))
          (module_keys_version cache) &&
        match indexed_result (cached_index cache)
            (dict_entries (globals_dict s)) with
        | Some _ => true
        | None => false
        end
    | LoadBuiltin =>
        dict_exact (globals_dict s) &&
        Nat.eqb (dict_keys_version (globals_dict s))
          (module_keys_version cache) &&
        dict_exact (builtins_dict s) &&
        Nat.eqb (dict_keys_version (builtins_dict s))
          (builtin_keys_version cache) &&
        match indexed_result (cached_index cache)
            (dict_entries (builtins_dict s)) with
        | Some _ => true
        | None => false
        end
    end.

  Definition fast_path_precondition
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : Prop :=
    match kind with
    | LoadModule =>
        exists key result,
          dict_exact (globals_dict s) = true /\
          dict_keys_version (globals_dict s) = module_keys_version cache /\
          nth_error (dict_entries (globals_dict s)) (cached_index cache) =
            Some (key, Some result)
    | LoadBuiltin =>
        exists key result,
          dict_exact (globals_dict s) = true /\
          dict_keys_version (globals_dict s) = module_keys_version cache /\
          dict_exact (builtins_dict s) = true /\
          dict_keys_version (builtins_dict s) = builtin_keys_version cache /\
          nth_error (dict_entries (builtins_dict s)) (cached_index cache) =
            Some (key, Some result)
    end.

  Definition module_cache_sound (cache : Cache) (s : State) : Prop :=
    NoDup (map fst (dict_entries (globals_dict s))) /\
    forall key result,
      dict_keys_version (globals_dict s) = module_keys_version cache ->
      nth_error (dict_entries (globals_dict s)) (cached_index cache) =
        Some (key, Some result) ->
      key = queried_name s.

  Definition builtin_cache_sound (cache : Cache) (s : State) : Prop :=
    NoDup (map fst (dict_entries (builtins_dict s))) /\
    (dict_keys_version (globals_dict s) = module_keys_version cache ->
      lookup_key (queried_name s) (dict_entries (globals_dict s)) = None) /\
    forall key result,
      dict_keys_version (builtins_dict s) = builtin_keys_version cache ->
      nth_error (dict_entries (builtins_dict s)) (cached_index cache) =
        Some (key, Some result) ->
      key = queried_name s.

  Definition installation_precondition
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : Prop :=
    match kind with
    | LoadModule => module_cache_sound cache s
    | LoadBuiltin => builtin_cache_sound cache s
    end.

  Definition fast_step
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : Outcome :=
    let dict :=
      match kind with
      | LoadModule => globals_dict s
      | LoadBuiltin => builtins_dict s
      end in
    match indexed_result (cached_index cache) (dict_entries dict) with
    | Some (_, result) => finish s result
    | None => raise_internal s
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_load_global
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : Outcome :=
    if guard_load_global kind cache s
    then fast_step kind cache s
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
    induction entries as [|[key value] rest IH];
      intros [|index] name result Hnodup Hnth;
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

  Theorem load_global_guard_sufficient :
    forall kind cache s,
      guard_load_global kind cache s = true ->
      fast_path_precondition kind cache s.
  Proof.
    intros kind cache s Hguard.
    destruct kind; simpl in Hguard |- *.
    - repeat rewrite andb_true_iff in Hguard.
      destruct Hguard as [[Hexact Hversion] Hindex].
      apply Nat.eqb_eq in Hversion.
      destruct (indexed_result (cached_index cache)
        (dict_entries (globals_dict s))) as [[key result]|] eqn:Hresult;
        try discriminate.
      exists key, result. repeat split; try assumption.
      apply indexed_result_some. exact Hresult.
    - repeat rewrite andb_true_iff in Hguard.
      destruct Hguard as [[[[Hglobals_exact Hglobals_version]
        Hbuiltins_exact] Hbuiltins_version] Hindex].
      apply Nat.eqb_eq in Hglobals_version, Hbuiltins_version.
      destruct (indexed_result (cached_index cache)
        (dict_entries (builtins_dict s))) as [[key result]|] eqn:Hresult;
        try discriminate.
      exists key, result. repeat split; try assumption.
      apply indexed_result_some. exact Hresult.
  Qed.

  Theorem load_global_refinement :
    forall kind cache s,
      installation_precondition kind cache s ->
      guard_load_global kind cache s = true ->
      contextual_refinement
        (specialized_load_global kind cache s)
        (generic_load_global s).
  Proof.
    intros kind cache s Hinstall Hguard.
    pose proof
      (load_global_guard_sufficient kind cache s Hguard) as Hpre.
    destruct kind; simpl in Hinstall, Hpre.
    - destruct Hinstall as [Hnodup Hname].
      destruct Hpre as (key & result & Hexact & Hversion & Hnth).
      pose proof (Hname key result Hversion Hnth) as Hkey. subst key.
      pose proof (unique_index_lookup
        (dict_entries (globals_dict s)) (cached_index cache)
        (queried_name s) result Hnodup Hnth) as Hlookup.
      unfold contextual_refinement, specialized_load_global.
      rewrite Hguard. unfold fast_step, generic_load_global, indexed_result.
      rewrite Hnth, Hlookup. reflexivity.
    - destruct Hinstall as [Hnodup [Habsent Hname]].
      destruct Hpre as
        (key & result & Hglobals_exact & Hglobals_version &
          Hbuiltins_exact & Hbuiltins_version & Hnth).
      pose proof (Habsent Hglobals_version) as Hglobal_lookup.
      pose proof (Hname key result Hbuiltins_version Hnth) as Hkey.
      subst key.
      pose proof (unique_index_lookup
        (dict_entries (builtins_dict s)) (cached_index cache)
        (queried_name s) result Hnodup Hnth) as Hbuiltin_lookup.
      unfold contextual_refinement, specialized_load_global.
      rewrite Hguard. unfold fast_step, generic_load_global, indexed_result.
      rewrite Hnth, Hglobal_lookup, Hbuiltin_lookup. reflexivity.
  Qed.

  Theorem load_global_deopt_preservation :
    forall kind cache s,
      guard_load_global kind cache s = false ->
      contextual_refinement
        (generic_load_global (deopt s))
        (generic_load_global s).
  Proof. reflexivity. Qed.

  Definition dispatch_load_global
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : Outcome :=
    if guard_load_global kind cache s
    then specialized_load_global kind cache s
    else generic_load_global (deopt s).

  Theorem dispatch_load_global_matches_generic :
    forall kind cache s,
      installation_precondition kind cache s ->
      contextual_refinement
        (dispatch_load_global kind cache s)
        (generic_load_global s).
  Proof.
    intros kind cache s Hinstall. unfold dispatch_load_global.
    destruct (guard_load_global kind cache s) eqn:Hguard.
    - apply load_global_refinement; assumption.
    - eapply load_global_deopt_preservation. exact Hguard.
  Qed.

  (** Matching numeric versions without construction provenance does not say
      which source name the cached index denotes. *)
  Definition provenance_counterexample_dict : GlobalDict :=
    {| dict_exact := true; dict_keys_version := 7;
       dict_entries := [(1, Some 10); (2, Some 20)] |}.

  Definition provenance_counterexample_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 0;
       cached_index := 0 |}.

  Definition provenance_counterexample_state : State :=
    {| stack := []; ip := 3; exc := None;
       globals_dict := provenance_counterexample_dict;
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 4;
            dict_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example version_without_index_provenance_is_unsound :
    guard_load_global LoadModule provenance_counterexample_cache
        provenance_counterexample_state = true /\
    ~ installation_precondition LoadModule provenance_counterexample_cache
        provenance_counterexample_state /\
    ~ contextual_refinement
        (specialized_load_global LoadModule provenance_counterexample_cache
          provenance_counterexample_state)
        (generic_load_global provenance_counterexample_state).
  Proof.
    split; [reflexivity|].
    split.
    - intros [_ Hname].
      specialize (Hname 1 10 eq_refl eq_refl). discriminate.
    - cbv. discriminate.
  Qed.
End CPythonLoadGlobal.

Print Assumptions CPythonLoadGlobal.load_global_guard_sufficient.
Print Assumptions CPythonLoadGlobal.load_global_refinement.
Print Assumptions CPythonLoadGlobal.load_global_deopt_preservation.
Print Assumptions CPythonLoadGlobal.dispatch_load_global_matches_generic.
Print Assumptions CPythonLoadGlobal.version_without_index_provenance_is_unsound.
