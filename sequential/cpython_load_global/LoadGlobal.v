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
    (** The mapping-visible contents may differ from the raw [PyDictObject]
        table for a dict subclass overriding [__getitem__].  It is ignored
        for exact dictionaries. *)
    dict_mapping_entries : list dict_entry;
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

  Definition mapping_lookup (name : nat) (dict : GlobalDict) : option nat :=
    if dict_exact dict
    then lookup_key name (dict_entries dict)
    else lookup_key name (dict_mapping_entries dict).

  (** [_PyEval_LoadGlobalStackRef] performs the ordered lookup.  When either
      namespace is not exact it uses the mapping protocol; [mapping_lookup]
      records the only observable distinction needed here. *)
  Definition generic_load_global (s : State) : Outcome :=
    match mapping_lookup (queried_name s) (globals_dict s) with
    | Some result => finish s result
    | None =>
        match mapping_lookup (queried_name s) (builtins_dict s) with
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
      rewrite Hguard.
      unfold fast_step, generic_load_global, mapping_lookup, indexed_result.
      rewrite Hnth, Hexact, Hlookup. reflexivity.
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
      rewrite Hguard.
      unfold fast_step, generic_load_global, mapping_lookup, indexed_result.
      rewrite Hnth, Hglobals_exact, Hglobal_lookup, Hbuiltins_exact,
        Hbuiltin_lookup. reflexivity.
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

  (** Guard-mutation semantics used by the RQ2 analyzer.  Exact-dict
      relaxations remain open until the raw dict-layout contract is strong
      enough to cover subclasses; the three removals below only expose
      version stability and the non-null physical precondition. *)
  Inductive LoadGlobalGuardRemoval : Type :=
  | RemoveGlobalsExactness
  | RemoveBuiltinsExactness
  | RemoveGlobalsVersion
  | RemoveBuiltinsVersion
  | RemoveIndexedNonNull.

  Definition guard_load_global_weakened
      (removed : LoadGlobalGuardRemoval)
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : bool :=
    match kind, removed with
    | LoadModule, RemoveGlobalsExactness =>
        Nat.eqb (dict_keys_version (globals_dict s))
          (module_keys_version cache) &&
        match indexed_result (cached_index cache)
            (dict_entries (globals_dict s)) with
        | Some _ => true
        | None => false
        end
    | LoadModule, RemoveGlobalsVersion =>
        dict_exact (globals_dict s) &&
        match indexed_result (cached_index cache)
            (dict_entries (globals_dict s)) with
        | Some _ => true
        | None => false
        end
    | LoadModule, RemoveIndexedNonNull =>
        dict_exact (globals_dict s) &&
        Nat.eqb (dict_keys_version (globals_dict s))
          (module_keys_version cache)
    | LoadBuiltin, RemoveGlobalsVersion =>
        dict_exact (globals_dict s) &&
        dict_exact (builtins_dict s) &&
        Nat.eqb (dict_keys_version (builtins_dict s))
          (builtin_keys_version cache) &&
        match indexed_result (cached_index cache)
            (dict_entries (builtins_dict s)) with
        | Some _ => true
        | None => false
        end
    | LoadBuiltin, RemoveGlobalsExactness =>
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
    | LoadBuiltin, RemoveBuiltinsExactness =>
        dict_exact (globals_dict s) &&
        Nat.eqb (dict_keys_version (globals_dict s))
          (module_keys_version cache) &&
        Nat.eqb (dict_keys_version (builtins_dict s))
          (builtin_keys_version cache) &&
        match indexed_result (cached_index cache)
            (dict_entries (builtins_dict s)) with
        | Some _ => true
        | None => false
        end
    | LoadBuiltin, RemoveBuiltinsVersion =>
        dict_exact (globals_dict s) &&
        Nat.eqb (dict_keys_version (globals_dict s))
          (module_keys_version cache) &&
        dict_exact (builtins_dict s) &&
        match indexed_result (cached_index cache)
            (dict_entries (builtins_dict s)) with
        | Some _ => true
        | None => false
        end
    | LoadBuiltin, RemoveIndexedNonNull =>
        dict_exact (globals_dict s) &&
        Nat.eqb (dict_keys_version (globals_dict s))
          (module_keys_version cache) &&
        dict_exact (builtins_dict s) &&
        Nat.eqb (dict_keys_version (builtins_dict s))
          (builtin_keys_version cache)
    | _, _ => false
    end.

  Definition specialized_load_global_weakened
      (removed : LoadGlobalGuardRemoval)
      (kind : LoadGlobalKind) (cache : Cache) (s : State) : Outcome :=
    if guard_load_global_weakened removed kind cache s
    then fast_step kind cache s
    else Deoptimized (deopt s).

  Definition module_stale_version_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 0;
       cached_index := 0 |}.

  Definition module_stale_version_state : State :=
    {| stack := []; ip := 3; exc := None;
       globals_dict :=
         {| dict_exact := true; dict_keys_version := 8;
            dict_entries := [(1, Some 10); (2, Some 20)];
            dict_mapping_entries := [] |};
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 4;
            dict_entries := []; dict_mapping_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example module_version_guard_is_necessary :
    installation_precondition LoadModule module_stale_version_cache
      module_stale_version_state /\
    guard_load_global LoadModule module_stale_version_cache
      module_stale_version_state = false /\
    guard_load_global_weakened RemoveGlobalsVersion LoadModule
      module_stale_version_cache module_stale_version_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsVersion LoadModule
          module_stale_version_cache module_stale_version_state)
        (generic_load_global module_stale_version_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + intros key result Hversion. discriminate.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  Definition builtin_stale_globals_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 5;
       cached_index := 0 |}.

  Definition builtin_stale_globals_state : State :=
    {| stack := []; ip := 4; exc := None;
       globals_dict :=
         {| dict_exact := true; dict_keys_version := 8;
            dict_entries := [(2, Some 30)]; dict_mapping_entries := [] |};
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 5;
            dict_entries := [(2, Some 20)]; dict_mapping_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example builtin_globals_version_guard_is_necessary :
    installation_precondition LoadBuiltin builtin_stale_globals_cache
      builtin_stale_globals_state /\
    guard_load_global LoadBuiltin builtin_stale_globals_cache
      builtin_stale_globals_state = false /\
    guard_load_global_weakened RemoveGlobalsVersion LoadBuiltin
      builtin_stale_globals_cache builtin_stale_globals_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsVersion LoadBuiltin
          builtin_stale_globals_cache builtin_stale_globals_state)
        (generic_load_global builtin_stale_globals_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + split.
        * intros Hversion. discriminate.
        * intros key result Hversion Hnth.
          cbv in Hnth. inversion Hnth. reflexivity.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  Definition builtin_stale_builtins_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 5;
       cached_index := 0 |}.

  Definition builtin_stale_builtins_state : State :=
    {| stack := []; ip := 5; exc := None;
       globals_dict :=
         {| dict_exact := true; dict_keys_version := 7;
            dict_entries := []; dict_mapping_entries := [] |};
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 6;
            dict_entries := [(1, Some 10); (2, Some 20)];
            dict_mapping_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example builtin_builtins_version_guard_is_necessary :
    installation_precondition LoadBuiltin builtin_stale_builtins_cache
      builtin_stale_builtins_state /\
    guard_load_global LoadBuiltin builtin_stale_builtins_cache
      builtin_stale_builtins_state = false /\
    guard_load_global_weakened RemoveBuiltinsVersion LoadBuiltin
      builtin_stale_builtins_cache builtin_stale_builtins_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveBuiltinsVersion LoadBuiltin
          builtin_stale_builtins_cache builtin_stale_builtins_state)
        (generic_load_global builtin_stale_builtins_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + split.
        * intros Hversion. reflexivity.
        * intros key result Hversion. discriminate.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  Definition module_null_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 0;
       cached_index := 0 |}.

  Definition module_null_state : State :=
    {| stack := []; ip := 6; exc := None;
       globals_dict :=
         {| dict_exact := true; dict_keys_version := 7;
            dict_entries := [(2, None)]; dict_mapping_entries := [] |};
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 4;
            dict_entries := [(2, Some 20)]; dict_mapping_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example module_nonnull_guard_is_necessary :
    installation_precondition LoadModule module_null_cache module_null_state /\
    guard_load_global LoadModule module_null_cache module_null_state = false /\
    guard_load_global_weakened RemoveIndexedNonNull LoadModule
      module_null_cache module_null_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveIndexedNonNull LoadModule
          module_null_cache module_null_state)
        (generic_load_global module_null_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + intros key result Hversion Hnth. discriminate.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  Definition builtin_null_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 5;
       cached_index := 0 |}.

  Definition builtin_null_state : State :=
    {| stack := []; ip := 7; exc := None;
       globals_dict :=
         {| dict_exact := true; dict_keys_version := 7;
            dict_entries := []; dict_mapping_entries := [] |};
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 5;
            dict_entries := [(2, None)]; dict_mapping_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example builtin_nonnull_guard_is_necessary :
    installation_precondition LoadBuiltin builtin_null_cache
      builtin_null_state /\
    guard_load_global LoadBuiltin builtin_null_cache builtin_null_state = false /\
    guard_load_global_weakened RemoveIndexedNonNull LoadBuiltin
      builtin_null_cache builtin_null_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveIndexedNonNull LoadBuiltin
          builtin_null_cache builtin_null_state)
        (generic_load_global builtin_null_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + split.
        * intros Hversion. reflexivity.
        * intros key result Hversion Hnth. discriminate.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  Definition module_subclass_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 0;
       cached_index := 0 |}.

  Definition module_subclass_state : State :=
    {| stack := []; ip := 8; exc := None;
       globals_dict :=
         {| dict_exact := false; dict_keys_version := 7;
            dict_entries := [(2, Some 20)];
            dict_mapping_entries := [(2, Some 30)] |};
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 4;
            dict_entries := []; dict_mapping_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example module_exactness_guard_is_necessary :
    installation_precondition LoadModule module_subclass_cache
      module_subclass_state /\
    guard_load_global LoadModule module_subclass_cache
      module_subclass_state = false /\
    guard_load_global_weakened RemoveGlobalsExactness LoadModule
      module_subclass_cache module_subclass_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsExactness LoadModule
          module_subclass_cache module_subclass_state)
        (generic_load_global module_subclass_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + intros key result Hversion Hnth.
        cbv in Hnth. inversion Hnth. reflexivity.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  Definition builtin_globals_subclass_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 5;
       cached_index := 0 |}.

  Definition builtin_globals_subclass_state : State :=
    {| stack := []; ip := 9; exc := None;
       globals_dict :=
         {| dict_exact := false; dict_keys_version := 7;
            dict_entries := [];
            dict_mapping_entries := [(2, Some 30)] |};
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 5;
            dict_entries := [(2, Some 20)]; dict_mapping_entries := [] |};
       queried_name := 2; push_null := false |}.

  Example builtin_globals_exactness_guard_is_necessary :
    installation_precondition LoadBuiltin builtin_globals_subclass_cache
      builtin_globals_subclass_state /\
    guard_load_global LoadBuiltin builtin_globals_subclass_cache
      builtin_globals_subclass_state = false /\
    guard_load_global_weakened RemoveGlobalsExactness LoadBuiltin
      builtin_globals_subclass_cache builtin_globals_subclass_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveGlobalsExactness LoadBuiltin
          builtin_globals_subclass_cache builtin_globals_subclass_state)
        (generic_load_global builtin_globals_subclass_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + split.
        * intros _. reflexivity.
        * intros key result Hversion Hnth.
          cbv in Hnth. inversion Hnth. reflexivity.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  Definition builtin_builtins_subclass_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 5;
       cached_index := 0 |}.

  Definition builtin_builtins_subclass_state : State :=
    {| stack := []; ip := 10; exc := None;
       globals_dict :=
         {| dict_exact := true; dict_keys_version := 7;
            dict_entries := []; dict_mapping_entries := [] |};
       builtins_dict :=
         {| dict_exact := false; dict_keys_version := 5;
            dict_entries := [(2, Some 20)];
            dict_mapping_entries := [(2, Some 30)] |};
       queried_name := 2; push_null := false |}.

  Example builtin_builtins_exactness_guard_is_necessary :
    installation_precondition LoadBuiltin builtin_builtins_subclass_cache
      builtin_builtins_subclass_state /\
    guard_load_global LoadBuiltin builtin_builtins_subclass_cache
      builtin_builtins_subclass_state = false /\
    guard_load_global_weakened RemoveBuiltinsExactness LoadBuiltin
      builtin_builtins_subclass_cache builtin_builtins_subclass_state = true /\
    ~ contextual_refinement
        (specialized_load_global_weakened RemoveBuiltinsExactness LoadBuiltin
          builtin_builtins_subclass_cache builtin_builtins_subclass_state)
        (generic_load_global builtin_builtins_subclass_state).
  Proof.
    split.
    - split.
      + repeat constructor; simpl; intuition congruence.
      + split.
        * intros _. reflexivity.
        * intros key result Hversion Hnth.
          cbv in Hnth. inversion Hnth. reflexivity.
    - split; [reflexivity|].
      split; [reflexivity|].
      cbv. discriminate.
  Qed.

  (** Matching numeric versions without construction provenance does not say
      which source name the cached index denotes. *)
  Definition provenance_counterexample_dict : GlobalDict :=
    {| dict_exact := true; dict_keys_version := 7;
       dict_entries := [(1, Some 10); (2, Some 20)];
       dict_mapping_entries := [] |}.

  Definition provenance_counterexample_cache : Cache :=
    {| module_keys_version := 7; builtin_keys_version := 0;
       cached_index := 0 |}.

  Definition provenance_counterexample_state : State :=
    {| stack := []; ip := 3; exc := None;
       globals_dict := provenance_counterexample_dict;
       builtins_dict :=
         {| dict_exact := true; dict_keys_version := 4;
            dict_entries := []; dict_mapping_entries := [] |};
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
Print Assumptions CPythonLoadGlobal.module_version_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.builtin_globals_version_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.builtin_builtins_version_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.module_nonnull_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.builtin_nonnull_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.module_exactness_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.builtin_globals_exactness_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.builtin_builtins_exactness_guard_is_necessary.
Print Assumptions CPythonLoadGlobal.version_without_index_provenance_is_unsound.
