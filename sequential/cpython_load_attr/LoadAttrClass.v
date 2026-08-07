From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** Logical model for CPython 3.15 class attribute specializations.  Generic
    lookup may invoke metaclass descriptors or user code; a successful cache
    contract and the appropriate class/metaclass version guards rule those
    observable behaviors out. *)
Module CPythonLoadAttrClass.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EMetaclassDescriptorCall
  | EMetaclassUserCode
  | EClassLookup.

  Inductive specialization_kind : Type :=
  | ClassImmutableMetaclass
  | ClassWithMetaclassCheck.

  Inductive lookup_behavior : Type :=
  | LookupCachedClassDescriptor (descriptor : nat)
  | LookupMetaclassDescriptor (result : nat)
  | LookupMetaclassUserCode (result : nat)
  | LookupClassDynamic (result : nat)
  | LookupMissing.

  Record class_object : Type := {
    class_version : nat;
    metaclass_version : nat;
    class_generic_behavior : lookup_behavior;
  }.

  Inductive value : Type :=
  | VClass (object : class_object)
  | VDescriptor (descriptor : nat)
  | VResult (payload : nat)
  | VOther
  | VNull.

  Record Cache : Type := {
    cache_kind : specialization_kind;
    expected_class_version : nat;
    expected_meta_version : nat;
    cached_descriptor : nat;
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

  Definition finish_cached
      (s : State) (rest : list value) (descriptor : nat) : Outcome :=
    Normal {| stack := VDescriptor descriptor :: rest;
              ip := S (ip s); exc := None; events := events s |}.

  Definition finish_result
      (s : State) (rest : list value) (result : nat) (ev : event) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s); exc := None; events := events s ++ [ev] |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s; ip := ip s; exc := Some e;
              events := events s |}.

  Definition generic_load_attr (s : State) : Outcome :=
    match stack s with
    | VClass object :: rest =>
        match class_generic_behavior object with
        | LookupCachedClassDescriptor descriptor =>
            finish_cached s rest descriptor
        | LookupMetaclassDescriptor result =>
            finish_result s rest result EMetaclassDescriptorCall
        | LookupMetaclassUserCode result =>
            finish_result s rest result EMetaclassUserCode
        | LookupClassDynamic result =>
            finish_result s rest result EClassLookup
        | LookupMissing => raise_without_pop s EAttributeError
        end
    | _ :: _ => raise_without_pop s EAttributeError
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition metaclass_guard (cache : Cache) (object : class_object) : bool :=
    match cache_kind cache with
    | ClassImmutableMetaclass => true
    | ClassWithMetaclassCheck =>
        Nat.eqb (metaclass_version object) (expected_meta_version cache)
    end.

  Definition guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VClass object :: _ =>
        Nat.eqb (class_version object) (expected_class_version cache) &&
        metaclass_guard cache object
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest,
      stack s = VClass object :: rest /\
      class_version object = expected_class_version cache /\
      metaclass_guard cache object = true.

  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    forall object rest,
      stack s = VClass object :: rest ->
      class_version object = expected_class_version cache ->
      metaclass_guard cache object = true ->
      class_generic_behavior object =
        LookupCachedClassDescriptor (cached_descriptor cache).

  Definition deopt (s : State) : State := s.

  Definition specialized (cache : Cache) (s : State) : Outcome :=
    if guard cache s then
      match stack s with
      | VClass _ :: rest => finish_cached s rest (cached_descriptor cache)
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
    intros cache [stk pc pending trace] Hguard.
    destruct stk as [|v rest]; [discriminate|].
    destruct v as [object|descriptor|result| | ]; try discriminate.
    simpl in Hguard. apply andb_true_iff in Hguard as [Hclass Hmeta].
    apply Nat.eqb_eq in Hclass.
    exists object, rest. repeat split; assumption || reflexivity.
  Qed.

  Theorem guarded_refinement :
    forall cache s,
      cache_sound cache s ->
      guard cache s = true ->
      contextual_refinement (specialized cache s) (generic_load_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (guard_sufficient cache s Hguard)
      as (object & rest & Hstack & Hclass & Hmeta).
    pose proof (Hsound object rest Hstack Hclass Hmeta) as Hbehavior.
    unfold contextual_refinement, specialized. rewrite Hguard, Hstack.
    unfold generic_load_attr. rewrite Hstack, Hbehavior. reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall cache s,
      guard cache s = false ->
      contextual_refinement
        (generic_load_attr (deopt s)) (generic_load_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    if guard cache s
    then specialized cache s
    else generic_load_attr (deopt s).

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s ->
      dispatch cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound. unfold dispatch.
    destruct (guard cache s) eqn:Hguard; [|reflexivity].
    apply guarded_refinement; assumption.
  Qed.

  (** Omitting the metaclass-version guard is unsound in general: the class
      version can remain unchanged while a mutable metaclass changes lookup to
      execute observable descriptor code. *)
  Example missing_metaclass_guard_counterexample :
    let object :=
      {| class_version := 7;
         metaclass_version := 12;
         class_generic_behavior := LookupMetaclassDescriptor 99 |} in
    let cache :=
      {| cache_kind := ClassWithMetaclassCheck;
         expected_class_version := 7;
         expected_meta_version := 11;
         cached_descriptor := 42 |} in
    let s := {| stack := [VClass object]; ip := 0; exc := None; events := [] |} in
    Nat.eqb (class_version object) (expected_class_version cache) = true /\
    finish_cached s [] (cached_descriptor cache) <> generic_load_attr s.
  Proof. simpl. split; [reflexivity|discriminate]. Qed.
End CPythonLoadAttrClass.

Print Assumptions CPythonLoadAttrClass.guard_sufficient.
Print Assumptions CPythonLoadAttrClass.guarded_refinement.
Print Assumptions CPythonLoadAttrClass.deopt_preservation.
Print Assumptions CPythonLoadAttrClass.dispatch_matches_generic.
Print Assumptions CPythonLoadAttrClass.missing_metaclass_guard_counterexample.
