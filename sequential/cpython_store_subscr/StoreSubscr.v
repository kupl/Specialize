From Stdlib Require Import List String Bool ZArith PeanoNat.
From CRIS.common Require Import CRIS.

Import ListNotations.
Open Scope Z_scope.

(** Logical semantics for CPython 3.15.0b4's specialized subscript stores.
    Container mutation is retained in [Stored] after the three operands leave
    the evaluation stack, making alias-visible effects observable.  Reference
    counting, allocation failure, free-threaded execution, tracing, Tier 2/JIT,
    and signals are outside this profile. *)
Module CPythonStoreSubscr.
  Inductive StoreSubscrKind : Type :=
  | StoreListInt
  | StoreDict.

  Inductive MappingBehavior : Type :=
  | MappingStores (result_tag : nat)
  | MappingRaises.

  Inductive value : Type :=
  | VData (payload : Z)
  | VExactInt (payload : Z) (compact : bool)
  | VIntSubclass (payload : Z)
  | VDictKey (payload : Z)
  | VUnhashableKey
  | VList (identity : nat) (items : list Z)
  | VListSubclass
      (identity : nat) (items : list Z) (behavior : MappingBehavior)
  | VDict (identity : nat) (exact : bool) (entries : list (Z * Z))
  | VMapping (identity : nat) (behavior : MappingBehavior)
  | VOther (identity : nat).

  Inductive exception : Type :=
  | EIndexError
  | ETypeError
  | EMappingError
  | EStackUnderflow
  | EInternalInvariant.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    lock_available : bool;
  }.

  Inductive Outcome : Type :=
  | Stored (state : State) (updated_container : value)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition value_payload (v : value) : Z :=
    match v with
    | VData z | VExactInt z _ | VIntSubclass z | VDictKey z => z
    | VUnhashableKey => 0
    | VList identity _ | VListSubclass identity _ _ | VDict identity _ _ |
      VMapping identity _ | VOther identity => Z.of_nat identity
    end.

  Fixpoint set_assoc (key payload : Z) (entries : list (Z * Z))
      : list (Z * Z) :=
    match entries with
    | [] => [(key, payload)]
    | (entry_key, entry_payload) :: rest =>
        if Z.eqb key entry_key
        then (key, payload) :: rest
        else (entry_key, entry_payload) :: set_assoc key payload rest
    end.

  Fixpoint replace_nth (items : list Z) (index : nat) (payload : Z)
      : list Z :=
    match items, index with
    | [], _ => []
    | _ :: rest, O => payload :: rest
    | item :: rest, S index' => item :: replace_nth rest index' payload
    end.

  Definition normalized_index (index : Z) (length : nat) : option nat :=
    let adjusted :=
      if Z.ltb index 0 then index + Z.of_nat length else index in
    if andb (Z.leb 0 adjusted) (Z.ltb adjusted (Z.of_nat length))
    then Some (Z.to_nat adjusted)
    else None.

  Definition stored
      (s : State) (rest : list value) (container : value) : Outcome :=
    Stored
      {| stack := rest;
         ip := S (ip s);
         exc := None;
         lock_available := lock_available s |}
      container.

  Definition raised
      (s : State) (rest : list value) (e : exception) : Outcome :=
    Raised
      {| stack := rest;
         ip := ip s;
         exc := Some e;
         lock_available := lock_available s |}.

  Definition list_store
      (s : State) (rest : list value) (identity : nat)
      (items : list Z) (index : Z) (assigned : value) : Outcome :=
    match normalized_index index (length items) with
    | Some physical =>
        stored s rest
          (VList identity (replace_nth items physical (value_payload assigned)))
    | None => raised s rest EIndexError
    end.

  Definition key_payload (sub : value) : option Z :=
    match sub with
    | VExactInt key _ | VIntSubclass key | VDictKey key => Some key
    | VUnhashableKey | VList _ _ | VListSubclass _ _ _ => None
    | other => Some (value_payload other)
    end.

  Definition dict_store
      (s : State) (rest : list value) (identity : nat) (exact : bool)
      (entries : list (Z * Z)) (sub assigned : value) : Outcome :=
    match key_payload sub with
    | Some key =>
        stored s rest
          (VDict identity exact
            (set_assoc key (value_payload assigned) entries))
    | None => raised s rest ETypeError
    end.

  (** [PyObject_SetItem] may dispatch arbitrary user mapping code.  Exact
      lists and any mapping whose current assignment slot is
      [_PyDict_StoreSubscript] use the two shared helper specifications. *)
  Definition generic_store_subscr (s : State) : Outcome :=
    match stack s with
    | (VExactInt index _ | VIntSubclass index) ::
        VList identity items :: assigned :: rest =>
        list_store s rest identity items index assigned
    | _ :: VList _ _ :: _ :: rest => raised s rest ETypeError
    | _ :: VListSubclass identity _ (MappingStores result_tag) ::
        _ :: rest =>
        stored s rest
          (VListSubclass identity [Z.of_nat result_tag]
            (MappingStores result_tag))
    | _ :: VListSubclass _ _ MappingRaises :: _ :: rest =>
        raised s rest EMappingError
    | sub :: VDict identity exact entries :: assigned :: rest =>
        dict_store s rest identity exact entries sub assigned
    | _ :: VMapping identity (MappingStores result_tag) :: _ :: rest =>
        stored s rest (VMapping identity (MappingStores result_tag))
    | _ :: VMapping _ MappingRaises :: _ :: rest =>
        raised s rest EMappingError
    | _ :: _ :: _ :: rest => raised s rest ETypeError
    | _ => raised s [] EStackUnderflow
    end.

  Definition guard_store_subscr
      (kind : StoreSubscrKind) (s : State) : bool :=
    match kind, stack s with
    | StoreListInt,
        VExactInt index true :: VList _ items :: _ :: _ =>
        andb (lock_available s)
          (match normalized_index index (length items) with
           | Some _ => true
           | None => false
           end)
    | StoreDict, _ :: VDict _ _ _ :: _ :: _ => true
    | _, _ => false
    end.

  (** Installation provenance is historical; all current-state facts needed
      by these two rules are rechecked by their execution guards. *)
  Definition installation_precondition
      (_ : StoreSubscrKind) (_ : State) : Prop := True.

  Definition fast_path_precondition
      (kind : StoreSubscrKind) (s : State) : Prop :=
    match kind with
    | StoreListInt =>
        exists index identity items assigned rest physical,
          stack s =
            VExactInt index true :: VList identity items :: assigned :: rest /\
          lock_available s = true /\
          normalized_index index (length items) = Some physical
    | StoreDict =>
        exists sub identity exact entries assigned rest,
          stack s = sub :: VDict identity exact entries :: assigned :: rest
    end.

  Definition fast_step
      (kind : StoreSubscrKind) (s : State) : Outcome :=
    match kind, stack s with
    | StoreListInt,
        VExactInt index true :: VList identity items :: assigned :: rest =>
        list_store s rest identity items index assigned
    | StoreDict,
        sub :: VDict identity exact entries :: assigned :: rest =>
        dict_store s rest identity exact entries sub assigned
    | _, _ => raised s (stack s) EInternalInvariant
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_store_subscr
      (kind : StoreSubscrKind) (s : State) : Outcome :=
    if guard_store_subscr kind s
    then fast_step kind s
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem store_subscr_guard_sufficient :
    forall kind s,
      installation_precondition kind s ->
      guard_store_subscr kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind [stk pc pending lock] _ Hguard.
    destruct kind.
    - destruct stk as [|sub tail].
      { cbn in Hguard. discriminate. }
      destruct sub as
        [data | index compact | subindex | key | | list_id list_items |
         subclass_id subclass_items subclass_behavior |
         dict_id dict_exact dict_entries | mapping_id behavior | other_id];
        try (cbn in Hguard; discriminate).
      destruct compact; try (cbn in Hguard; discriminate).
      destruct tail as [|container tail].
      { cbn in Hguard. discriminate. }
      destruct container as
        [data | other_index other_compact | subindex | key | |
         identity items | subclass_id subclass_items subclass_behavior |
         dict_id dict_exact dict_entries |
         mapping_id behavior | other_id];
        try (cbn in Hguard; discriminate).
      destruct tail as [|assigned rest].
      { cbn in Hguard. discriminate. }
      destruct lock; cbn in Hguard; try discriminate.
      destruct (normalized_index index (length items)) eqn:Hindex;
        cbn in Hguard; try discriminate.
      exists index, identity, items, assigned, rest, n.
      split; [reflexivity|].
      split; [reflexivity|exact Hindex].
    - destruct stk as [|sub tail].
      { cbn in Hguard. discriminate. }
      destruct tail as [|container tail].
      { cbn in Hguard. discriminate. }
      destruct container as
        [data | index compact | subindex | key | | list_id items |
         subclass_id subclass_items subclass_behavior |
         identity exact entries | mapping_id behavior | other_id];
        try (cbn in Hguard; discriminate).
      destruct tail as [|assigned rest].
      { cbn in Hguard. discriminate. }
      exists sub, identity, exact, entries, assigned, rest.
      reflexivity.
  Qed.

  Lemma fast_step_matches_generic :
    forall kind s,
      fast_path_precondition kind s ->
      fast_step kind s = generic_store_subscr s.
  Proof.
    intros kind [stk pc pending lock] Hpre.
    destruct kind; simpl in Hpre.
    - destruct Hpre as
        (index & identity & items & assigned & rest & physical &
          Hstack & Hlock & Hindex).
      subst stk lock. reflexivity.
    - destruct Hpre as
        (sub & identity & exact & entries & assigned & rest & Hstack).
      subst stk. destruct sub; reflexivity.
  Qed.

  Theorem store_subscr_refinement :
    forall kind s,
      installation_precondition kind s ->
      guard_store_subscr kind s = true ->
      contextual_refinement
        (specialized_store_subscr kind s)
        (generic_store_subscr s).
  Proof.
    intros kind s Hinstall Hguard.
    unfold contextual_refinement, specialized_store_subscr.
    rewrite Hguard.
    apply fast_step_matches_generic.
    eapply store_subscr_guard_sufficient; eassumption.
  Qed.

  Theorem store_subscr_deopt_preservation :
    forall kind s,
      guard_store_subscr kind s = false ->
      contextual_refinement
        (generic_store_subscr (deopt s))
        (generic_store_subscr s).
  Proof. reflexivity. Qed.

  Definition dispatch_store_subscr
      (kind : StoreSubscrKind) (s : State) : Outcome :=
    if guard_store_subscr kind s
    then specialized_store_subscr kind s
    else generic_store_subscr (deopt s).

  Theorem dispatch_store_subscr_matches_generic :
    forall kind s,
      installation_precondition kind s ->
      contextual_refinement
        (dispatch_store_subscr kind s)
        (generic_store_subscr s).
  Proof.
    intros kind s Hinstall.
    unfold dispatch_store_subscr.
    destruct (guard_store_subscr kind s) eqn:Hguard.
    - apply store_subscr_refinement; assumption.
    - eapply store_subscr_deopt_preservation. exact Hguard.
  Qed.

  (** Unlike binary arithmetic, list indexing does not invoke an overridden
      [__index__] on an [int] subclass: [_PyNumber_Index] returns any
      [PyLong_Check] value directly.  This example records that weakening
      exactness alone is therefore not an unsoundness witness in this proof
      profile. *)
  Definition subclass_counterexample : State :=
    {| stack := [VIntSubclass 0; VList 1 [10]; VData 99];
       ip := 3; exc := None; lock_available := true |}.

  Definition weakened_list_guard (s : State) : bool :=
    match stack s with
    | (VExactInt index true | VIntSubclass index) ::
        VList _ items :: _ :: _ =>
        andb (lock_available s)
          (match normalized_index index (length items) with
           | Some _ => true
           | None => false
           end)
    | _ => false
    end.

  Definition weakened_fast_step (s : State) : Outcome :=
    match stack s with
    | (VExactInt index _ | VIntSubclass index) ::
        VList identity items :: assigned :: rest =>
        list_store s rest identity items index assigned
    | _ => raised s (stack s) EInternalInvariant
    end.

  Definition specialized_store_list_weakened (s : State) : Outcome :=
    if weakened_list_guard s
    then weakened_fast_step s
    else Deoptimized (deopt s).

  Example weakened_list_guard_accepts_subclass :
    weakened_list_guard subclass_counterexample = true.
  Proof. reflexivity. Qed.

  Theorem weakened_list_refinement :
    forall s,
      weakened_list_guard s = true ->
      contextual_refinement
        (specialized_store_list_weakened s)
        (generic_store_subscr s).
  Proof.
    intros [stk pc pending lock] Hguard.
    unfold contextual_refinement, specialized_store_list_weakened.
    rewrite Hguard.
    destruct stk as [|sub tail]; cbn in Hguard |- *; try discriminate.
    destruct sub; cbn in Hguard |- *; try discriminate.
    - destruct compact; cbn in Hguard |- *; try discriminate.
      destruct tail as [|container tail]; cbn in Hguard |- *;
        try discriminate.
      destruct container; cbn in Hguard |- *; try discriminate.
      destruct tail as [|assigned rest]; cbn in Hguard |- *;
        try discriminate.
      reflexivity.
    - destruct tail as [|container tail]; cbn in Hguard |- *;
        try discriminate.
      destruct container; cbn in Hguard |- *; try discriminate.
      destruct tail as [|assigned rest]; cbn in Hguard |- *;
        try discriminate.
      reflexivity.
  Qed.

  Theorem weakened_list_subclass_example_matches_generic :
    contextual_refinement
        (specialized_store_list_weakened subclass_counterexample)
        (generic_store_subscr subclass_counterexample).
  Proof. reflexivity. Qed.
End CPythonStoreSubscr.

Print Assumptions CPythonStoreSubscr.store_subscr_guard_sufficient.
Print Assumptions CPythonStoreSubscr.store_subscr_refinement.
Print Assumptions CPythonStoreSubscr.store_subscr_deopt_preservation.
Print Assumptions CPythonStoreSubscr.dispatch_store_subscr_matches_generic.
Print Assumptions CPythonStoreSubscr.weakened_list_refinement.
Print Assumptions
  CPythonStoreSubscr.weakened_list_subclass_example_matches_generic.
