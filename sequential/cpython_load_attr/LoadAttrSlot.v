From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** Logical model of CPython 3.15's [LOAD_ATTR_SLOT].  The model deliberately
    leaves descriptor analysis, object layout, and type-version invalidation as
    one named hybrid contract.  The opcode proof itself is fully discharged. *)
Module CPythonLoadAttrSlot.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EDescriptorCall
  | EUserGetAttribute.

  Inductive lookup_behavior : Type :=
  | LookupSlot (offset : nat)
  | LookupDescriptor (result : nat)
  | LookupUserCode (result : nat)
  | LookupMissing.

  Record owner : Type := {
    owner_type_version : nat;
    owner_memory : nat -> option nat;
    owner_generic_behavior : lookup_behavior;
  }.

  Inductive value : Type :=
  | VOwner (object : owner)
  | VResult (payload : nat)
  | VNull.

  Record Cache : Type := {
    expected_type_version : nat;
    cached_offset : nat;
  }.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition finish (s : State) (rest : list value) (result : nat) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s);
              exc := None;
              events := events s |}.

  Definition finish_with_event
      (s : State) (rest : list value) (result : nat) (ev : event) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s);
              exc := None;
              events := events s ++ [ev] |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s;
              ip := ip s;
              exc := Some e;
              events := events s |}.

  Definition generic_load_attr (s : State) : Outcome :=
    match stack s with
    | VOwner object :: rest =>
        match owner_generic_behavior object with
        | LookupSlot offset =>
            match owner_memory object offset with
            | Some result => finish s rest result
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

  Definition present (entry : option nat) : bool :=
    match entry with Some _ => true | None => false end.

  (** The non-null check in [_LOAD_ATTR_SLOT] is part of the guard.  The
      free-threaded incref retry is outside this initial GIL-mode profile. *)
  Definition guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (expected_type_version cache) &&
        present (owner_memory object (cached_offset cache))
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest result,
      stack s = VOwner object :: rest /\
      owner_type_version object = expected_type_version cache /\
      owner_memory object (cached_offset cache) = Some result.

  (** Imaginary specification for the hybrid boundary.  It connects the
      source-level descriptor classification and cached byte offset to the
      generic lookup path for every object retaining the captured version. *)
  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    forall object rest result,
      stack s = VOwner object :: rest ->
      owner_type_version object = expected_type_version cache ->
      owner_memory object (cached_offset cache) = Some result ->
      owner_generic_behavior object = LookupSlot (cached_offset cache).

  Definition trusted_slot_read (cache : Cache) (object : owner) : option nat :=
    owner_memory object (cached_offset cache).

  Definition deopt (s : State) : State := s.

  Definition specialized (cache : Cache) (s : State) : Outcome :=
    if guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_slot_read cache object with
          | Some result => finish s rest result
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
      guard cache s = true ->
      fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace] Hguard.
    destruct stk as [|v rest]; [discriminate|].
    destruct v as [object|result|]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Hversion Hpresent].
    apply Nat.eqb_eq in Hversion.
    destruct (owner_memory object (cached_offset cache))
      as [result|] eqn:Hmemory; simpl in Hpresent; try discriminate.
    exists object, rest, result.
    repeat split; try assumption; reflexivity.
  Qed.

  Theorem guarded_refinement :
    forall cache s,
      cache_sound cache s ->
      guard cache s = true ->
      contextual_refinement (specialized cache s) (generic_load_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (guard_sufficient cache s Hguard)
      as (object & rest & result & Hstack & Hversion & Hmemory).
    pose proof (Hsound object rest result Hstack Hversion Hmemory) as Hlookup.
    unfold contextual_refinement, specialized.
    rewrite Hguard, Hstack.
    unfold trusted_slot_read.
    rewrite Hmemory.
    unfold generic_load_attr.
    rewrite Hstack, Hlookup, Hmemory.
    reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall cache s,
      guard cache s = false ->
      contextual_refinement
        (generic_load_attr (deopt s)) (generic_load_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    match specialized cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s ->
      dispatch cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound.
    destruct (guard cache s) eqn:Hguard.
    - unfold dispatch.
      pose proof (guarded_refinement cache s Hsound Hguard) as Heq.
      unfold contextual_refinement in Heq.
      rewrite Heq.
      unfold generic_load_attr.
      destruct (stack s) as [|v rest]; [reflexivity|].
      destruct v as [object|result|]; try reflexivity.
      destruct (owner_generic_behavior object)
        as [offset|result|result|]; try reflexivity.
      destruct (owner_memory object offset); reflexivity.
    - unfold dispatch, specialized.
      rewrite Hguard.
      reflexivity.
  Qed.

  (** A concrete unsoundness witness: a numeric type-version match alone does
      not rule out descriptor execution. *)
  Definition unsound_owner : owner :=
    {| owner_type_version := 7;
       owner_memory := fun offset => if Nat.eqb offset 3 then Some 11 else None;
       owner_generic_behavior := LookupDescriptor 29 |}.

  Definition unsound_state : State :=
    {| stack := [VOwner unsound_owner]; ip := 0; exc := None; events := [] |}.

  Definition unsound_cache : Cache :=
    {| expected_type_version := 7; cached_offset := 3 |}.

  Example version_and_nonnull_without_layout_contract_is_unsound :
    guard unsound_cache unsound_state = true /\
    specialized unsound_cache unsound_state <>
      generic_load_attr unsound_state.
  Proof. split; cbv; congruence. Qed.
End CPythonLoadAttrSlot.

Print Assumptions CPythonLoadAttrSlot.guard_sufficient.
Print Assumptions CPythonLoadAttrSlot.guarded_refinement.
Print Assumptions CPythonLoadAttrSlot.deopt_preservation.
Print Assumptions CPythonLoadAttrSlot.dispatch_matches_generic.
Print Assumptions
  CPythonLoadAttrSlot.version_and_nonnull_without_layout_contract_is_unsound.
