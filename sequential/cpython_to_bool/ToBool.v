From Stdlib Require Import List Bool ZArith.

Import ListNotations.

(** Shared logical semantics for the exact-value TO_BOOL specializations in
    CPython 3.15.  The model deliberately keeps custom truthiness in the
    generic path so exact-type guards exclude user code. *)
Module CPythonToBool.
  Inductive truth_kind : Type :=
  | KBool
  | KInt
  | KIntExact
  | KList
  | KNone
  | KString.

  (** A deliberately small snapshot of the part of [PyTypeObject] that
      determines generic truth testing.  [heap_slot_result] represents the
      result (or exception) produced when one of the three truthiness slots
      is present.  When all slots are absent CPython's generic rule is true. *)
  Record heap_type_snapshot : Type := {
    heap_type_id : nat;
    heap_type_version : nat;
    heap_has_nb_bool : bool;
    heap_has_mp_length : bool;
    heap_has_sq_length : bool;
    heap_slot_result : option bool;
  }.

  Inductive value : Type :=
  | VBool (payload : bool)
  | VInt (payload : Z) (compact : bool)
  | VIntSubclass
      (payload : Z) (compact : bool) (truth_override : option bool)
  | VList (length : nat)
  | VListSubclass (length : nat) (truth_override : option bool)
  | VNone
  | VString (codepoints : list nat)
  | VStringSubclass
      (codepoints : list nat) (truth_override : option bool)
  | VHeap (type : heap_type_snapshot)
  | VCustom (truth_result : option bool).

  Inductive exception : Type :=
  | EStackUnderflow
  | ETruthinessError
  | EInternalInvariant.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition finish (s : State) (rest : list value) (result : bool) : Outcome :=
    Normal {| stack := VBool result :: rest;
              ip := S (ip s);
              exc := None |}.

  Definition raise_without_pop (s : State) (error : exception) : Outcome :=
    Raised {| stack := stack s;
              ip := ip s;
              exc := Some error |}.

  Definition generic_truth_result (item : value) : option bool :=
    match item with
    | VBool result => Some result
    | VInt payload _ => Some (negb (Z.eqb payload 0))
    | VIntSubclass _ _ result => result
    | VList length => Some (negb (Nat.eqb length 0))
    | VListSubclass _ result => result
    | VNone => Some false
    | VString codepoints =>
        Some (match codepoints with [] => false | _ :: _ => true end)
    | VStringSubclass _ result => result
    | VHeap type =>
        if negb (heap_has_nb_bool type) &&
             (negb (heap_has_mp_length type) &&
              negb (heap_has_sq_length type))
        then Some true
        else heap_slot_result type
    | VCustom result => result
    end.

  Definition generic_to_bool (s : State) : Outcome :=
    match stack s with
    | item :: rest =>
        match generic_truth_result item with
        | Some result => finish s rest result
        | None => raise_without_pop s ETruthinessError
        end
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition is_fast_value (kind : truth_kind) (item : value) : bool :=
    match kind, item with
    | KBool, VBool _ => true
    | KInt, VInt _ compact => compact
    | KIntExact, VInt _ _ => true
    | KList, VList _ => true
    | KNone, VNone => true
    | KString, VString _ => true
    | _, _ => false
    end.

  (** Candidate guard relaxations used by the guard-analysis generator. *)
  Definition is_fast_value_including_subclasses
      (kind : truth_kind) (item : value) : bool :=
    match kind, item with
    | KInt, VInt _ compact
    | KInt, VIntSubclass _ compact _ => compact
    | KList, VList _ | KList, VListSubclass _ _ => true
    | KString, VString _ | KString, VStringSubclass _ _ => true
    | _, _ => is_fast_value kind item
    end.

  Definition is_exact_int_ignoring_compactness (item : value) : bool :=
    match item with
    | VInt _ _ => true
    | _ => false
    end.

  Definition is_int_including_unbounded_subclasses (item : value) : bool :=
    match item with
    | VInt _ _ | VIntSubclass _ _ _ => true
    | _ => false
    end.

  (** Payload projection performed by an exact-value fast path after a
      hypothetical subclass relaxation.  It intentionally erases custom
      [__bool__]/[__len__] dispatch. *)
  Definition erase_truth_override (item : value) : value :=
    match item with
    | VIntSubclass payload compact _ => VInt payload compact
    | VListSubclass length _ => VList length
    | VStringSubclass codepoints _ => VString codepoints
    | _ => item
    end.

  Definition guard_to_bool (kind : truth_kind) (s : State) : bool :=
    match stack s with
    | item :: _ => is_fast_value kind item
    | [] => false
    end.

  Definition fast_path_precondition (kind : truth_kind) (s : State) : Prop :=
    exists item rest,
      stack s = item :: rest /\
      is_fast_value kind item = true.

  (** Imaginary specification for the direct uops.  Each exact-value uop
      computes the same mathematical truth value as the generic operation;
      these paths neither allocate nor execute user code. *)
  Definition trusted_truth_fast (item : value) : bool :=
    match generic_truth_result item with
    | Some result => result
    | None => false
    end.

  (** Physical source protocols are normalized separately from truth-value
      semantics.  A consuming action writes its result directly.  A retaining
      action first leaves the original input above the result and a following
      cleanup pop removes that retained input. *)
  Inductive truth_stack_protocol : Type :=
  | TruthConsumingReplace
  | TruthRetainedInputThenPop.

  Definition truth_action_stack
      (protocol : truth_stack_protocol)
      (item : value) (result : bool) (rest : list value) : list value :=
    match protocol with
    | TruthConsumingReplace => VBool result :: rest
    | TruthRetainedInputThenPop => item :: VBool result :: rest
    end.

  Definition truth_cleanup_stack
      (protocol : truth_stack_protocol) (action_stack : list value)
      : list value :=
    match protocol with
    | TruthConsumingReplace => action_stack
    | TruthRetainedInputThenPop =>
        match action_stack with
        | _ :: retained_rest => retained_rest
        | [] => []
        end
    end.

  Definition run_truth_stack_protocol
      (protocol : truth_stack_protocol)
      (item : value) (result : bool) (rest : list value) : list value :=
    truth_cleanup_stack protocol
      (truth_action_stack protocol item result rest).

  Theorem truth_stack_protocol_replaces_one :
    forall protocol item result rest,
      run_truth_stack_protocol protocol item result rest =
      VBool result :: rest.
  Proof. intros []; reflexivity. Qed.

  Definition finish_with_stack_protocol
      (protocol : truth_stack_protocol)
      (s : State) (item : value) (rest : list value) (result : bool)
      : Outcome :=
    Normal {| stack := run_truth_stack_protocol protocol item result rest;
              ip := S (ip s);
              exc := None |}.

  Theorem finish_with_stack_protocol_agrees :
    forall protocol s item rest result,
      finish_with_stack_protocol protocol s item rest result =
      finish s rest result.
  Proof.
    intros. unfold finish_with_stack_protocol, finish.
    rewrite truth_stack_protocol_replaces_one. reflexivity.
  Qed.

  Lemma fast_value_has_generic_result :
    forall kind item,
      is_fast_value kind item = true ->
      exists result,
        generic_truth_result item = Some result /\
        trusted_truth_fast item = result.
  Proof.
    intros kind item Hfast.
    destruct kind, item; simpl in Hfast; try discriminate;
      eexists; split; reflexivity.
  Qed.

  Definition deopt (s : State) : State := s.

  Definition specialized_to_bool (kind : truth_kind) (s : State) : Outcome :=
    if guard_to_bool kind s then
      match stack s with
      | item :: rest => finish s rest (trusted_truth_fast item)
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition specialized_to_bool_with_stack
      (protocol : truth_stack_protocol)
      (kind : truth_kind) (s : State) : Outcome :=
    if guard_to_bool kind s then
      match stack s with
      | item :: rest =>
          finish_with_stack_protocol protocol s item rest
            (trusted_truth_fast item)
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem specialized_to_bool_with_stack_agrees :
    forall protocol kind s,
      specialized_to_bool_with_stack protocol kind s =
      specialized_to_bool kind s.
  Proof.
    intros protocol kind s.
    unfold specialized_to_bool_with_stack, specialized_to_bool.
    destruct (guard_to_bool kind s); [|reflexivity].
    destruct (stack s) as [|item rest]; [reflexivity|].
    apply finish_with_stack_protocol_agrees.
  Qed.

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem to_bool_guard_sufficient :
    forall kind s,
      guard_to_bool kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind [stk pc pending] Hguard.
    destruct stk as [|item rest].
    - discriminate.
    - exists item, rest. split; [reflexivity | exact Hguard].
  Qed.

  Theorem to_bool_refinement :
    forall kind s,
      guard_to_bool kind s = true ->
      contextual_refinement
        (specialized_to_bool kind s)
        (generic_to_bool s).
  Proof.
    intros kind s Hguard.
    destruct (to_bool_guard_sufficient kind s Hguard)
      as (item & rest & Hstack & Hfast).
    destruct (fast_value_has_generic_result kind item Hfast)
      as (result & Hresult & Htrusted).
    unfold contextual_refinement, specialized_to_bool.
    rewrite Hguard, Hstack, Htrusted.
    unfold generic_to_bool. rewrite Hstack, Hresult.
    reflexivity.
  Qed.

  Theorem to_bool_deopt_preservation :
    forall kind s,
      guard_to_bool kind s = false ->
      contextual_refinement
        (generic_to_bool (deopt s))
        (generic_to_bool s).
  Proof. reflexivity. Qed.

  Definition dispatch (kind : truth_kind) (s : State) : Outcome :=
    match specialized_to_bool kind s with
    | Deoptimized s' => generic_to_bool s'
    | out => out
    end.

  Definition dispatch_with_stack
      (protocol : truth_stack_protocol)
      (kind : truth_kind) (s : State) : Outcome :=
    match specialized_to_bool_with_stack protocol kind s with
    | Deoptimized s' => generic_to_bool s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall kind s,
      dispatch kind s = generic_to_bool s.
  Proof.
    intros kind s.
    destruct (guard_to_bool kind s) eqn:Hguard.
    - unfold dispatch.
      pose proof (to_bool_refinement kind s Hguard) as Heq.
      unfold contextual_refinement in Heq. rewrite Heq.
      unfold generic_to_bool.
      destruct (stack s) as [|item rest].
      + reflexivity.
      + destruct (generic_truth_result item); reflexivity.
    - unfold dispatch, specialized_to_bool. rewrite Hguard. reflexivity.
  Qed.

  Theorem dispatch_with_stack_matches_generic :
    forall protocol kind s,
      dispatch_with_stack protocol kind s = generic_to_bool s.
  Proof.
    intros protocol kind s.
    unfold dispatch_with_stack, dispatch.
    rewrite specialized_to_bool_with_stack_agrees.
    apply dispatch_matches_generic.
  Qed.

  (** Hybrid semantics for [TO_BOOL_ALWAYS_TRUE].  Unlike the exact-value
      cases above, its cache is constructed by validating the type's slots
      and its runtime guard compares only a type-version tag. *)
  Definition truth_slots_absent (type : heap_type_snapshot) : bool :=
    negb (heap_has_nb_bool type) &&
      (negb (heap_has_mp_length type) &&
       negb (heap_has_sq_length type)).

  Record AlwaysTrueCache : Type := {
    cached_truth_type_version : nat;
  }.

  Definition guard_always_true (cache : AlwaysTrueCache) (s : State) : bool :=
    match stack s with
    | VHeap type :: _ =>
        Nat.eqb (heap_type_version type) (cached_truth_type_version cache)
    | _ => false
    end.

  Definition always_true_fast_path_precondition
      (cache : AlwaysTrueCache) (s : State) : Prop :=
    exists type rest,
      stack s = VHeap type :: rest /\
      Nat.eqb
        (heap_type_version type) (cached_truth_type_version cache) = true.

  Definition always_true_cache_sound
      (cache : AlwaysTrueCache) (s : State) : Prop :=
    forall type rest,
      stack s = VHeap type :: rest ->
      Nat.eqb
        (heap_type_version type) (cached_truth_type_version cache) = true ->
      truth_slots_absent type = true.

  Definition specialized_always_true
      (cache : AlwaysTrueCache) (s : State) : Outcome :=
    if guard_always_true cache s then
      match stack s with
      | VHeap _ :: rest => finish s rest true
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem always_true_guard_sufficient :
    forall cache s,
      guard_always_true cache s = true ->
      always_true_fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending] Hguard.
    destruct stk as [|item rest].
    - discriminate.
    - destruct item as
        [b|z compact|z compact result|length|length result|
         |codepoints|codepoints result|type|result];
        try discriminate.
      exists type, rest. split; [reflexivity | exact Hguard].
  Qed.

  Theorem always_true_refinement :
    forall cache s,
      always_true_cache_sound cache s ->
      guard_always_true cache s = true ->
      contextual_refinement
        (specialized_always_true cache s)
        (generic_to_bool s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (always_true_guard_sufficient cache s Hguard)
      as (type & rest & Hstack & Hversion).
    pose proof (Hsound type rest Hstack Hversion) as Hslots.
    unfold contextual_refinement, specialized_always_true.
    rewrite Hguard, Hstack.
    unfold generic_to_bool. rewrite Hstack.
    simpl. unfold truth_slots_absent in Hslots. rewrite Hslots.
    reflexivity.
  Qed.

  Theorem always_true_deopt_preservation :
    forall cache s,
      guard_always_true cache s = false ->
      contextual_refinement
        (generic_to_bool (deopt s))
        (generic_to_bool s).
  Proof. reflexivity. Qed.

  Definition dispatch_always_true
      (cache : AlwaysTrueCache) (s : State) : Outcome :=
    match specialized_always_true cache s with
    | Deoptimized s' => generic_to_bool s'
    | out => out
    end.

  Theorem dispatch_always_true_matches_generic :
    forall cache s,
      always_true_cache_sound cache s ->
      dispatch_always_true cache s = generic_to_bool s.
  Proof.
    intros cache s Hsound.
    destruct (guard_always_true cache s) eqn:Hguard.
    - unfold dispatch_always_true.
      pose proof (always_true_refinement cache s Hsound Hguard) as Heq.
      unfold contextual_refinement in Heq. rewrite Heq.
      unfold generic_to_bool.
      destruct (stack s) as [|item rest].
      + reflexivity.
      + destruct (generic_truth_result item); reflexivity.
    - unfold dispatch_always_true, specialized_always_true.
      rewrite Hguard. reflexivity.
  Qed.

  (** RQ2 mutation semantics for deleting the runtime type-version check.
      The remaining shape check only establishes that the input is a heap
      object; it does not preserve the validated absence of truth slots. *)
  Definition guard_always_true_without_version (s : State) : bool :=
    match stack s with
    | VHeap _ :: _ => true
    | _ => false
    end.

  Definition specialized_always_true_without_version (s : State) : Outcome :=
    if guard_always_true_without_version s then
      match stack s with
      | VHeap _ :: rest => finish s rest true
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition stale_truth_type : heap_type_snapshot :=
    {| heap_type_id := 1;
       heap_type_version := 8;
       heap_has_nb_bool := true;
       heap_has_mp_length := false;
       heap_has_sq_length := false;
       heap_slot_result := Some false |}.

  Definition stale_truth_cache : AlwaysTrueCache :=
    {| cached_truth_type_version := 7 |}.

  Definition stale_truth_state : State :=
    {| stack := [VHeap stale_truth_type]; ip := 0; exc := None |}.

  Example always_true_version_guard_is_necessary :
    always_true_cache_sound stale_truth_cache stale_truth_state /\
    guard_always_true stale_truth_cache stale_truth_state = false /\
    guard_always_true_without_version stale_truth_state = true /\
    ~ contextual_refinement
        (specialized_always_true_without_version stale_truth_state)
        (generic_to_bool stale_truth_state).
  Proof.
    split.
    - intros type rest Hstack Hversion.
      inversion Hstack; subst. discriminate.
    - split; [reflexivity|].
      split; [reflexivity|].
      discriminate.
  Qed.

  (** Installation captures the validated type and its nonzero version.  The
      remaining contract is exactly the semantic statement supplied by
      CPython's version-tag invalidation mechanism. *)
  Record AlwaysTrueConstruction : Type := {
    captured_truth_type : heap_type_snapshot;
    captured_truth_version_nonzero :
      heap_type_version captured_truth_type <> 0;
    captured_validator_accepts :
      truth_slots_absent captured_truth_type = true;
  }.

  Definition install_always_true_cache
      (construction : AlwaysTrueConstruction) : AlwaysTrueCache :=
    {| cached_truth_type_version :=
         heap_type_version (captured_truth_type construction) |}.

  Definition truth_type_version_invalidation_contract
      (construction : AlwaysTrueConstruction) : Prop :=
    forall current_type,
      heap_type_version current_type =
        heap_type_version (captured_truth_type construction) ->
      truth_slots_absent current_type =
        truth_slots_absent (captured_truth_type construction).

  Theorem installed_always_true_cache_sound :
    forall construction,
      truth_type_version_invalidation_contract construction ->
      forall s,
        always_true_cache_sound (install_always_true_cache construction) s.
  Proof.
    intros construction Hinvalidation s type rest Hstack Hversion.
    apply Nat.eqb_eq in Hversion.
    rewrite (Hinvalidation type Hversion).
    exact (captured_validator_accepts construction).
  Qed.

  Record AlwaysTrueCertifiedInput : Type := {
    always_true_input_construction : AlwaysTrueConstruction;
    always_true_input_state : State;
    always_true_input_invalidation :
      truth_type_version_invalidation_contract
        always_true_input_construction;
  }.

  Definition always_true_input_cache
      (input : AlwaysTrueCertifiedInput) : AlwaysTrueCache :=
    install_always_true_cache (always_true_input_construction input).

  Theorem always_true_input_cache_sound :
    forall input,
      always_true_cache_sound
        (always_true_input_cache input) (always_true_input_state input).
  Proof.
    intros input.
    apply installed_always_true_cache_sound.
    exact (always_true_input_invalidation input).
  Qed.

  (** A matching version guard alone is intentionally insufficient.  This
      executable counterexample models a mutation that changes [nb_bool]
      without invalidating the cached tag. *)
  Definition unsound_mutated_type : heap_type_snapshot :=
    {| heap_type_id := 1;
       heap_type_version := 7;
       heap_has_nb_bool := true;
       heap_has_mp_length := false;
       heap_has_sq_length := false;
       heap_slot_result := Some false |}.

  Definition unsound_always_true_cache : AlwaysTrueCache :=
    {| cached_truth_type_version := 7 |}.

  Definition unsound_always_true_state : State :=
    {| stack := [VHeap unsound_mutated_type]; ip := 0; exc := None |}.

  Example version_guard_without_invalidation_is_unsound :
    guard_always_true unsound_always_true_cache unsound_always_true_state = true /\
    specialized_always_true unsound_always_true_cache unsound_always_true_state <>
      generic_to_bool unsound_always_true_state.
  Proof. split; [reflexivity | discriminate]. Qed.
End CPythonToBool.

Print Assumptions CPythonToBool.to_bool_refinement.
Print Assumptions CPythonToBool.dispatch_matches_generic.
Print Assumptions CPythonToBool.dispatch_always_true_matches_generic.
Print Assumptions CPythonToBool.always_true_version_guard_is_necessary.
Print Assumptions CPythonToBool.version_guard_without_invalidation_is_unsound.
