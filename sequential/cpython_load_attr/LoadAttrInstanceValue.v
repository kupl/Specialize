From Stdlib Require Import List String Bool.
From CRIS.common Require Import CRIS.

Import ListNotations.

(** Hybrid logical model for CPython 3.15.0b4's
    LOAD_ATTR_INSTANCE_VALUE specialization. *)
Module CPythonLoadAttr.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EDescriptorCall
  | EUserGetAttribute.

  Inductive lookup_behavior : Type :=
  | LookupDirect (offset : nat)
  | LookupDescriptor (result : nat)
  | LookupUserCode (result : nat)
  | LookupMissing.

  Record owner : Type := {
    owner_type_version : nat;
    owner_inline_values_valid : bool;
    owner_slot : nat -> option nat;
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

  (** The generic path deliberately includes descriptor and arbitrary
      user-code observations. *)
  Definition generic_load_attr (s : State) : Outcome :=
    match stack s with
    | VOwner object :: rest =>
        match owner_generic_behavior object with
        | LookupDirect offset =>
            match owner_slot object offset with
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

  Definition slot_present (slot : option nat) : bool :=
    match slot with Some _ => true | None => false end.

  Definition guard_load_attr (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (expected_type_version cache) &&
        owner_inline_values_valid object &&
        slot_present (owner_slot object (cached_offset cache))
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest result,
      stack s = VOwner object :: rest /\
      Nat.eqb (owner_type_version object) (expected_type_version cache) = true /\
      owner_inline_values_valid object = true /\
      owner_slot object (cached_offset cache) = Some result.

  (** Imaginary specification supplied by the specialization engine/type
      invariant. Version and layout guards alone cannot prove this property:
      it connects the cached slot to generic attribute lookup, including the
      fact that no descriptor or user code should run. *)
  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    forall object rest result,
      stack s = VOwner object :: rest ->
      Nat.eqb (owner_type_version object) (expected_type_version cache) = true ->
      owner_inline_values_valid object = true ->
      owner_slot object (cached_offset cache) = Some result ->
      owner_generic_behavior object = LookupDirect (cached_offset cache).

  Definition trusted_load_instance_value
      (cache : Cache) (object : owner) : option nat :=
    owner_slot object (cached_offset cache).

  Definition deopt (s : State) : State := s.

  Definition specialized_load_attr (cache : Cache) (s : State) : Outcome :=
    if guard_load_attr cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_load_instance_value cache object with
          | Some result => finish s rest result
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem load_attr_guard_sufficient :
    forall cache s,
      guard_load_attr cache s = true ->
      fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace] Hguard.
    destruct stk as [|v rest]; first discriminate.
    destruct v as [object|result|]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Hversion_valid Hslot].
    apply andb_true_iff in Hversion_valid as [Hversion Hvalid].
    destruct (owner_slot object (cached_offset cache))
      as [result|] eqn:Hslot_value;
      simpl in Hslot; try discriminate.
    exists object, rest, result.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem load_attr_refinement :
    forall cache s,
      cache_sound cache s ->
      guard_load_attr cache s = true ->
      contextual_refinement
        (specialized_load_attr cache s)
        (generic_load_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (load_attr_guard_sufficient cache s Hguard)
      as (object & rest & result & Hstack & Hversion & Hvalid & Hslot).
    pose proof (Hsound object rest result Hstack Hversion Hvalid Hslot)
      as Hgeneric.
    unfold contextual_refinement, specialized_load_attr.
    rewrite Hguard.
    rewrite Hstack.
    unfold trusted_load_instance_value.
    rewrite Hslot.
    unfold generic_load_attr.
    rewrite Hstack.
    rewrite Hgeneric.
    rewrite Hslot.
    reflexivity.
  Qed.

  Theorem load_attr_deopt_preservation :
    forall cache s,
      guard_load_attr cache s = false ->
      contextual_refinement
        (generic_load_attr (deopt s))
        (generic_load_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    match specialized_load_attr cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s ->
      dispatch cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound.
    destruct (guard_load_attr cache s) eqn:Hguard.
    - unfold dispatch.
      pose proof (load_attr_refinement cache s Hsound Hguard) as Heq.
      unfold contextual_refinement in Heq.
      rewrite Heq.
      unfold generic_load_attr.
      destruct (stack s) as [|v rest]; first reflexivity.
      destruct v as [object|result|]; try reflexivity.
      destruct (owner_generic_behavior object)
        as [offset|result|result|]; try reflexivity.
      destruct (owner_slot object offset); reflexivity.
    - unfold dispatch, specialized_load_attr.
      rewrite Hguard.
      reflexivity.
  Qed.

End CPythonLoadAttr.

Print Assumptions CPythonLoadAttr.load_attr_guard_sufficient.
Print Assumptions CPythonLoadAttr.load_attr_refinement.
Print Assumptions CPythonLoadAttr.load_attr_deopt_preservation.
Print Assumptions CPythonLoadAttr.dispatch_matches_generic.
