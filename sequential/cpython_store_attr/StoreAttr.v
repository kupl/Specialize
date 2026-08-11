From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** Logical model of CPython 3.15's [STORE_ATTR_SLOT].  Descriptor analysis,
    raw object layout, and recursive type-version invalidation form one named
    hybrid contract; the opcode and deoptimization proofs are discharged. *)
Module CPythonStoreAttr.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EDescriptorSet
  | EUserSetAttribute
  | EInlineValueInserted
  | EDictValueModified.

  Inductive store_behavior : Type :=
  | StoreSlot (offset : nat)
  | StoreManagedInline (offset : nat)
  | StoreManagedDict (hint : nat)
  | StoreDescriptor
  | StoreUserCode
  | StoreMissing.

  Inductive value : Type :=
  | VOwnerRef (owner_id : nat)
  | VData (payload : nat).

  Record owner : Type := {
    owner_type_version : nat;
    owner_memory : nat -> option value;
    owner_store_behavior : store_behavior;
    owner_lock_available : bool;
    owner_dict_materialized : bool;
    owner_inline_values_valid : bool;
    owner_dict_lock_available : bool;
    owner_hint_usable : nat -> bool;
    owner_hint_name_matches : nat -> bool;
  }.

  Record Cache : Type := {
    expected_type_version : nat;
    cached_offset : nat;
  }.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    heap : nat -> option owner;
    events : list event;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition write_memory
      (memory : nat -> option value) (offset : nat) (new_value : value)
      : nat -> option value :=
    fun query => if Nat.eqb query offset then Some new_value else memory query.

  Definition update_owner
      (object : owner) (offset : nat) (new_value : value) : owner :=
    {| owner_type_version := owner_type_version object;
       owner_memory := write_memory (owner_memory object) offset new_value;
       owner_store_behavior := owner_store_behavior object;
       owner_lock_available := owner_lock_available object;
       owner_dict_materialized := owner_dict_materialized object;
       owner_inline_values_valid := owner_inline_values_valid object;
       owner_dict_lock_available := owner_dict_lock_available object;
       owner_hint_usable := owner_hint_usable object;
       owner_hint_name_matches := owner_hint_name_matches object |}.

  Definition update_heap
      (memory : nat -> option owner) (owner_id : nat) (object : owner)
      : nat -> option owner :=
    fun query => if Nat.eqb query owner_id then Some object else memory query.

  Definition finish_write
      (s : State) (rest : list value) (owner_id : nat) (object : owner)
      (offset : nat) (new_value : value) : Outcome :=
    Normal
      {| stack := rest;
         ip := S (ip s);
         exc := None;
         heap := update_heap (heap s) owner_id
           (update_owner object offset new_value);
         events := events s |}.

  Definition finish_with_event
      (s : State) (rest : list value) (ev : event) : Outcome :=
    Normal
      {| stack := rest;
         ip := S (ip s);
         exc := None;
         heap := heap s;
         events := events s ++ [ev] |}.

  Definition finish_inline_write
      (s : State) (rest : list value) (owner_id : nat) (object : owner)
      (offset : nat) (new_value : value) : Outcome :=
    let insertion_events :=
      match owner_memory object offset with
      | Some _ => events s
      | None => events s ++ [EInlineValueInserted]
      end in
    Normal
      {| stack := rest;
         ip := S (ip s);
         exc := None;
         heap := update_heap (heap s) owner_id
           (update_owner object offset new_value);
         events := insertion_events |}.

  Definition finish_dict_write
      (s : State) (rest : list value) (owner_id : nat) (object : owner)
      (hint : nat) (new_value : value) : Outcome :=
    Normal
      {| stack := rest;
         ip := S (ip s);
         exc := None;
         heap := update_heap (heap s) owner_id
           (update_owner object hint new_value);
         events := events s ++ [EDictValueModified] |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some e;
         heap := heap s;
         events := events s |}.

  Definition generic_store_attr (s : State) : Outcome :=
    match stack s with
    | VOwnerRef owner_id :: new_value :: rest =>
        match heap s owner_id with
        | Some object =>
            match owner_store_behavior object with
            | StoreSlot offset =>
                finish_write s rest owner_id object offset new_value
            | StoreManagedInline offset =>
                finish_inline_write s rest owner_id object offset new_value
            | StoreManagedDict hint =>
                finish_dict_write s rest owner_id object hint new_value
            | StoreDescriptor => finish_with_event s rest EDescriptorSet
            | StoreUserCode => finish_with_event s rest EUserSetAttribute
            | StoreMissing => raise_without_pop s EAttributeError
            end
        | None => raise_without_pop s EAttributeError
        end
    | _ :: _ :: _ => raise_without_pop s EAttributeError
    | _ => raise_without_pop s EStackUnderflow
    end.

  Definition guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwnerRef owner_id :: _ :: _ =>
        match heap s owner_id with
        | Some object =>
            Nat.eqb (owner_type_version object)
              (expected_type_version cache) && owner_lock_available object
        | None => false
        end
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists owner_id new_value rest object,
      stack s = VOwnerRef owner_id :: new_value :: rest /\
      heap s owner_id = Some object /\
      owner_type_version object = expected_type_version cache /\
      owner_lock_available object = true.

  (** Imaginary specification for the source-to-semantics boundary. *)
  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    forall owner_id new_value rest object,
      stack s = VOwnerRef owner_id :: new_value :: rest ->
      heap s owner_id = Some object ->
      owner_type_version object = expected_type_version cache ->
      owner_store_behavior object = StoreSlot (cached_offset cache).

  Definition trusted_slot_write
      (cache : Cache) (s : State) (rest : list value) (owner_id : nat)
      (object : owner) (new_value : value) : Outcome :=
    finish_write s rest owner_id object (cached_offset cache) new_value.

  Definition deopt (s : State) : State := s.

  Definition specialized (cache : Cache) (s : State) : Outcome :=
    if guard cache s then
      match stack s with
      | VOwnerRef owner_id :: new_value :: rest =>
          match heap s owner_id with
          | Some object =>
              trusted_slot_write cache s rest owner_id object new_value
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
    intros cache [stk pc pending memory trace] Hguard.
    unfold guard in Hguard.
    destruct stk as [|top tail]; [now cbn in Hguard|].
    destruct top as [owner_id|payload]; [|now cbn in Hguard].
    destruct tail as [|new_value rest]; [now cbn in Hguard|].
    cbn in Hguard.
    destruct (memory owner_id) as [object|] eqn:Hheap;
      [|now cbn in Hguard].
    apply andb_true_iff in Hguard as [Hversion Hlock].
    apply Nat.eqb_eq in Hversion.
    exists owner_id, new_value, rest, object.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem guarded_refinement :
    forall cache s,
      cache_sound cache s ->
      guard cache s = true ->
      contextual_refinement (specialized cache s) (generic_store_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (guard_sufficient cache s Hguard)
      as (owner_id & new_value & rest & object & Hstack & Hheap &
          Hversion & Hlock).
    pose proof
      (Hsound owner_id new_value rest object Hstack Hheap Hversion) as Hrouting.
    unfold contextual_refinement, specialized.
    rewrite Hguard, Hstack, Hheap.
    unfold generic_store_attr.
    rewrite Hstack, Hheap, Hrouting.
    reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall cache s,
      guard cache s = false ->
      contextual_refinement
        (generic_store_attr (deopt s)) (generic_store_attr s).
  Proof. reflexivity. Qed.

  Definition guard_instance_value (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwnerRef owner_id :: _ :: _ =>
        match heap s owner_id with
        | Some object =>
            owner_lock_available object &&
            (Nat.eqb (owner_type_version object)
               (expected_type_version cache) &&
             (negb (owner_dict_materialized object) &&
              owner_inline_values_valid object))
        | None => false
        end
    | _ => false
    end.

  Definition instance_value_fast_path_precondition
      (cache : Cache) (s : State) : Prop :=
    exists owner_id new_value rest object,
      stack s = VOwnerRef owner_id :: new_value :: rest /\
      heap s owner_id = Some object /\
      owner_lock_available object = true /\
      owner_type_version object = expected_type_version cache /\
      owner_dict_materialized object = false /\
      owner_inline_values_valid object = true.

  Definition instance_value_cache_sound (cache : Cache) (s : State) : Prop :=
    forall owner_id new_value rest object,
      stack s = VOwnerRef owner_id :: new_value :: rest ->
      heap s owner_id = Some object ->
      owner_type_version object = expected_type_version cache ->
      owner_store_behavior object =
        StoreManagedInline (cached_offset cache).

  Definition trusted_instance_value_write
      (cache : Cache) (s : State) (rest : list value) (owner_id : nat)
      (object : owner) (new_value : value) : Outcome :=
    finish_inline_write
      s rest owner_id object (cached_offset cache) new_value.

  Definition specialized_instance_value
      (cache : Cache) (s : State) : Outcome :=
    if guard_instance_value cache s then
      match stack s with
      | VOwnerRef owner_id :: new_value :: rest =>
          match heap s owner_id with
          | Some object =>
              trusted_instance_value_write
                cache s rest owner_id object new_value
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem instance_value_guard_sufficient :
    forall cache s,
      guard_instance_value cache s = true ->
      instance_value_fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending memory trace] Hguard.
    unfold guard_instance_value in Hguard.
    destruct stk as [|top tail]; [now cbn in Hguard|].
    destruct top as [owner_id|payload]; [|now cbn in Hguard].
    destruct tail as [|new_value rest]; [now cbn in Hguard|].
    cbn in Hguard.
    destruct (memory owner_id) as [object|] eqn:Hheap;
      [|now cbn in Hguard].
    apply andb_true_iff in Hguard as [Hlock Hguard].
    apply andb_true_iff in Hguard as [Hversion Hguard].
    apply andb_true_iff in Hguard as [Hdict Hvalid].
    apply Nat.eqb_eq in Hversion.
    apply negb_true_iff in Hdict.
    exists owner_id, new_value, rest, object.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem instance_value_guarded_refinement :
    forall cache s,
      instance_value_cache_sound cache s ->
      guard_instance_value cache s = true ->
      contextual_refinement
        (specialized_instance_value cache s) (generic_store_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (instance_value_guard_sufficient cache s Hguard)
      as (owner_id & new_value & rest & object & Hstack & Hheap &
          Hlock & Hversion & Hdict & Hvalid).
    pose proof
      (Hsound owner_id new_value rest object Hstack Hheap Hversion) as Hrouting.
    unfold contextual_refinement, specialized_instance_value.
    rewrite Hguard, Hstack, Hheap.
    unfold generic_store_attr. rewrite Hstack, Hheap, Hrouting.
    reflexivity.
  Qed.

  Theorem instance_value_deopt_preservation :
    forall cache s,
      guard_instance_value cache s = false ->
      contextual_refinement
        (generic_store_attr (deopt s)) (generic_store_attr s).
  Proof. reflexivity. Qed.

  Definition cached_dict_value_present (cache : Cache) (object : owner) : bool :=
    match owner_memory object (cached_offset cache) with
    | Some _ => true
    | None => false
    end.

  Definition guard_with_hint (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwnerRef owner_id :: _ :: _ =>
        match heap s owner_id with
        | Some object =>
            Nat.eqb (owner_type_version object)
              (expected_type_version cache) &&
            (owner_dict_materialized object &&
             (owner_dict_lock_available object &&
              (owner_hint_usable object (cached_offset cache) &&
               (owner_hint_name_matches object (cached_offset cache) &&
                cached_dict_value_present cache object))))
        | None => false
        end
    | _ => false
    end.

  Definition with_hint_fast_path_precondition
      (cache : Cache) (s : State) : Prop :=
    exists owner_id new_value rest object old_value,
      stack s = VOwnerRef owner_id :: new_value :: rest /\
      heap s owner_id = Some object /\
      owner_type_version object = expected_type_version cache /\
      owner_dict_materialized object = true /\
      owner_dict_lock_available object = true /\
      owner_hint_usable object (cached_offset cache) = true /\
      owner_hint_name_matches object (cached_offset cache) = true /\
      owner_memory object (cached_offset cache) = Some old_value.

  Definition with_hint_cache_sound (cache : Cache) (s : State) : Prop :=
    forall owner_id new_value rest object,
      stack s = VOwnerRef owner_id :: new_value :: rest ->
      heap s owner_id = Some object ->
      owner_type_version object = expected_type_version cache ->
      owner_store_behavior object = StoreManagedDict (cached_offset cache).

  Definition trusted_with_hint_write
      (cache : Cache) (s : State) (rest : list value) (owner_id : nat)
      (object : owner) (new_value : value) : Outcome :=
    finish_dict_write s rest owner_id object (cached_offset cache) new_value.

  Definition specialized_with_hint (cache : Cache) (s : State) : Outcome :=
    if guard_with_hint cache s then
      match stack s with
      | VOwnerRef owner_id :: new_value :: rest =>
          match heap s owner_id with
          | Some object =>
              trusted_with_hint_write cache s rest owner_id object new_value
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem with_hint_guard_sufficient :
    forall cache s,
      guard_with_hint cache s = true ->
      with_hint_fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending memory trace] Hguard.
    unfold guard_with_hint in Hguard.
    destruct stk as [|top tail]; [now cbn in Hguard|].
    destruct top as [owner_id|payload]; [|now cbn in Hguard].
    destruct tail as [|new_value rest]; [now cbn in Hguard|].
    cbn in Hguard.
    destruct (memory owner_id) as [object|] eqn:Hheap;
      [|now cbn in Hguard].
    apply andb_true_iff in Hguard as [Hversion Hguard].
    apply andb_true_iff in Hguard as [Hdict Hguard].
    apply andb_true_iff in Hguard as [Hlock Hguard].
    apply andb_true_iff in Hguard as [Husable Hguard].
    apply andb_true_iff in Hguard as [Hname Hpresent].
    apply Nat.eqb_eq in Hversion.
    unfold cached_dict_value_present in Hpresent.
    destruct (owner_memory object (cached_offset cache)) as [old_value|]
      eqn:Hold; [|discriminate].
    exists owner_id, new_value, rest, object, old_value.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem with_hint_guarded_refinement :
    forall cache s,
      with_hint_cache_sound cache s ->
      guard_with_hint cache s = true ->
      contextual_refinement
        (specialized_with_hint cache s) (generic_store_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (with_hint_guard_sufficient cache s Hguard)
      as (owner_id & new_value & rest & object & old_value & Hstack & Hheap &
          Hversion & Hdict & Hlock & Husable & Hname & Hold).
    pose proof
      (Hsound owner_id new_value rest object Hstack Hheap Hversion) as Hrouting.
    unfold contextual_refinement, specialized_with_hint.
    rewrite Hguard, Hstack, Hheap.
    unfold generic_store_attr. rewrite Hstack, Hheap, Hrouting.
    reflexivity.
  Qed.

  Theorem with_hint_deopt_preservation :
    forall cache s,
      guard_with_hint cache s = false ->
      contextual_refinement
        (generic_store_attr (deopt s)) (generic_store_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch_instance_value (cache : Cache) (s : State) : Outcome :=
    if guard_instance_value cache s
    then specialized_instance_value cache s
    else generic_store_attr (deopt s).

  Theorem dispatch_instance_value_matches_generic :
    forall cache s,
      instance_value_cache_sound cache s ->
      dispatch_instance_value cache s = generic_store_attr s.
  Proof.
    intros cache s Hsound. unfold dispatch_instance_value.
    destruct (guard_instance_value cache s) eqn:Hguard.
    - apply instance_value_guarded_refinement; assumption.
    - reflexivity.
  Qed.

  Definition dispatch_with_hint (cache : Cache) (s : State) : Outcome :=
    if guard_with_hint cache s
    then specialized_with_hint cache s
    else generic_store_attr (deopt s).

  Theorem dispatch_with_hint_matches_generic :
    forall cache s,
      with_hint_cache_sound cache s ->
      dispatch_with_hint cache s = generic_store_attr s.
  Proof.
    intros cache s Hsound. unfold dispatch_with_hint.
    destruct (guard_with_hint cache s) eqn:Hguard.
    - apply with_hint_guarded_refinement; assumption.
    - reflexivity.
  Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    match specialized cache s with
    | Deoptimized s' => generic_store_attr s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s -> dispatch cache s = generic_store_attr s.
  Proof.
    intros cache s Hsound.
    destruct (guard cache s) eqn:Hguard.
    - destruct (guard_sufficient cache s Hguard)
        as (owner_id & new_value & rest & object & Hstack & Hheap &
            Hversion & Hlock).
      pose proof
        (Hsound owner_id new_value rest object Hstack Hheap Hversion)
        as Hrouting.
      unfold dispatch, specialized. rewrite Hguard, Hstack, Hheap.
      unfold generic_store_attr. rewrite Hstack, Hheap, Hrouting.
      reflexivity.
    - unfold dispatch, specialized. rewrite Hguard. reflexivity.
  Qed.

  Definition unsound_owner : owner :=
    {| owner_type_version := 7;
       owner_memory := fun _ => None;
       owner_store_behavior := StoreDescriptor;
       owner_lock_available := true;
       owner_dict_materialized := false;
       owner_inline_values_valid := true;
       owner_dict_lock_available := true;
       owner_hint_usable := fun _ => true;
       owner_hint_name_matches := fun _ => true |}.

  Definition unsound_state : State :=
    {| stack := [VOwnerRef 1; VData 42];
       ip := 0;
       exc := None;
       heap := fun owner_id =>
         if Nat.eqb owner_id 1 then Some unsound_owner else None;
       events := [] |}.

  Definition unsound_cache : Cache :=
    {| expected_type_version := 7; cached_offset := 3 |}.

  Example version_and_lock_without_routing_contract_is_unsound :
    guard unsound_cache unsound_state = true /\
    specialized unsound_cache unsound_state <>
      generic_store_attr unsound_state.
  Proof. split; cbv; congruence. Qed.
End CPythonStoreAttr.

Print Assumptions CPythonStoreAttr.guard_sufficient.
Print Assumptions CPythonStoreAttr.guarded_refinement.
Print Assumptions CPythonStoreAttr.deopt_preservation.
Print Assumptions CPythonStoreAttr.dispatch_matches_generic.
Print Assumptions CPythonStoreAttr.instance_value_guard_sufficient.
Print Assumptions CPythonStoreAttr.instance_value_guarded_refinement.
Print Assumptions CPythonStoreAttr.instance_value_deopt_preservation.
Print Assumptions CPythonStoreAttr.with_hint_guard_sufficient.
Print Assumptions CPythonStoreAttr.with_hint_guarded_refinement.
Print Assumptions CPythonStoreAttr.dispatch_instance_value_matches_generic.
Print Assumptions CPythonStoreAttr.dispatch_with_hint_matches_generic.
Print Assumptions CPythonStoreAttr.with_hint_deopt_preservation.
Print Assumptions
  CPythonStoreAttr.version_and_lock_without_routing_contract_is_unsound.
