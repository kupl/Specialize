From Stdlib Require Import List Bool Arith.
Import ListNotations.

(** Completion-level semantics for [CALL_ALLOC_AND_ENTER_INIT].  The fast
    completion includes GenericAlloc, the Python __init__ frame, and the
    EXIT_INIT_CHECK/RETURN_VALUE cleanup shim. *)
Module CPythonCallAllocInit.
  Inductive value := VClass (identity : nat) | VArg (identity : nat)
                   | VInstance (identity : nat) | VResult (identity : nat).
  Inductive exception := ECall (identity : nat) | EStackUnderflow.
  Inductive completion := Returned (result : value) | Raised (error : exception).

  Record State := {
    stack : list value;
    ip : nat;
    exc : option exception;
    pep523_default : bool;
    self_is_null : bool;
    callable_is_type : bool;
    type_version_matches : bool;
    recursion_has_two_frames : bool;
    stack_space_available : bool;
    generic_class_completion : completion;
    init_shim_completion : completion;
  }.

  Inductive Outcome := Normal (state : State) | Exception (state : State)
                     | Deoptimized (state : State).

  Definition guard_alloc_init (s : State) : bool :=
    pep523_default s && self_is_null s && callable_is_type s &&
    type_version_matches s && recursion_has_two_frames s &&
    stack_space_available s.

  Definition guard_alloc_init_consuming (s : State) : bool :=
    pep523_default s && self_is_null s && callable_is_type s &&
    type_version_matches s && stack_space_available s.

  Definition complete (s : State) (c : completion) : Outcome :=
    match c with
    | Returned result =>
        Normal {| stack := [result]; ip := S (ip s); exc := None;
          pep523_default := pep523_default s; self_is_null := self_is_null s;
          callable_is_type := callable_is_type s;
          type_version_matches := type_version_matches s;
          recursion_has_two_frames := recursion_has_two_frames s;
          stack_space_available := stack_space_available s;
          generic_class_completion := generic_class_completion s;
          init_shim_completion := init_shim_completion s |}
    | Raised error =>
        Exception {| stack := stack s; ip := ip s; exc := Some error;
          pep523_default := pep523_default s; self_is_null := self_is_null s;
          callable_is_type := callable_is_type s;
          type_version_matches := type_version_matches s;
          recursion_has_two_frames := recursion_has_two_frames s;
          stack_space_available := stack_space_available s;
          generic_class_completion := generic_class_completion s;
          init_shim_completion := init_shim_completion s |}
    end.

  Definition generic_call (s : State) := complete s (generic_class_completion s).
  Definition specialized_call (s : State) :=
    if guard_alloc_init s then complete s (init_shim_completion s)
    else Deoptimized s.
  Definition specialized_call_consuming (s : State) :=
    if guard_alloc_init_consuming s
    then complete s (init_shim_completion s)
    else Deoptimized s.
  Definition deopt (s : State) := s.
  Definition fast_path_precondition (s : State) : Prop := guard_alloc_init s = true.
  Definition fast_path_precondition_consuming (s : State) : Prop :=
    guard_alloc_init_consuming s = true.
  Definition contextual_refinement (implementation specification : Outcome) : Prop :=
    implementation = specification.
  Definition init_cache_contract (s : State) : Prop :=
    init_shim_completion s = generic_class_completion s.

  Theorem guard_sufficient : forall s, guard_alloc_init s = true -> fast_path_precondition s.
  Proof. auto. Qed.
  Theorem refinement : forall s, init_cache_contract s -> guard_alloc_init s = true ->
    contextual_refinement (specialized_call s) (generic_call s).
  Proof.
    intros s Hcontract Hg. unfold contextual_refinement, specialized_call,
      generic_call, init_cache_contract in *. rewrite Hg, Hcontract. reflexivity.
  Qed.
  Theorem deopt_preservation : forall s, guard_alloc_init s = false ->
    contextual_refinement (generic_call (deopt s)) (generic_call s).
  Proof. intros; reflexivity. Qed.

  Theorem guard_sufficient_consuming : forall s,
    guard_alloc_init_consuming s = true ->
    fast_path_precondition_consuming s.
  Proof. auto. Qed.
  Theorem refinement_consuming : forall s,
    init_cache_contract s -> guard_alloc_init_consuming s = true ->
    contextual_refinement (specialized_call_consuming s) (generic_call s).
  Proof.
    intros s Hcontract Hg. unfold contextual_refinement,
      specialized_call_consuming, generic_call, init_cache_contract in *.
    rewrite Hg, Hcontract. reflexivity.
  Qed.
  Theorem deopt_preservation_consuming : forall s,
    guard_alloc_init_consuming s = false ->
    contextual_refinement (generic_call (deopt s)) (generic_call s).
  Proof. intros; reflexivity. Qed.

  Definition dispatch_alloc_init (s : State) : Outcome :=
    if guard_alloc_init s
    then specialized_call s
    else generic_call (deopt s).

  Theorem dispatch_alloc_init_matches_generic : forall s,
    init_cache_contract s ->
    dispatch_alloc_init s = generic_call s.
  Proof.
    intros s Hcontract. unfold dispatch_alloc_init.
    destruct (guard_alloc_init s) eqn:Hguard.
    - apply refinement; assumption.
    - reflexivity.
  Qed.

  Definition dispatch_alloc_init_consuming (s : State) : Outcome :=
    if guard_alloc_init_consuming s
    then specialized_call_consuming s
    else generic_call (deopt s).

  Theorem dispatch_alloc_init_consuming_matches_generic : forall s,
    init_cache_contract s ->
    dispatch_alloc_init_consuming s = generic_call s.
  Proof.
    intros s Hcontract. unfold dispatch_alloc_init_consuming.
    destruct (guard_alloc_init_consuming s) eqn:Hguard.
    - apply refinement_consuming; assumption.
    - reflexivity.
  Qed.

  (** Guard-minimality model shared by the split 3.15 protocol and the
      consuming 3.14 protocol.  A removed component is replaced by [true];
      all other source guards remain live. *)
  Inductive GuardComponent :=
  | GuardPep523
  | GuardSelfNull
  | GuardCallableType
  | GuardTypeVersion
  | GuardRecursion
  | GuardStackSpace.

  Definition component_eqb (left right : GuardComponent) : bool :=
    match left, right with
    | GuardPep523, GuardPep523
    | GuardSelfNull, GuardSelfNull
    | GuardCallableType, GuardCallableType
    | GuardTypeVersion, GuardTypeVersion
    | GuardRecursion, GuardRecursion
    | GuardStackSpace, GuardStackSpace => true
    | _, _ => false
    end.

  Definition retained
      (removed component : GuardComponent) (condition : bool) : bool :=
    if component_eqb removed component then true else condition.

  Definition guard_alloc_init_without
      (removed : GuardComponent) (s : State) : bool :=
    retained removed GuardPep523 (pep523_default s) &&
    retained removed GuardSelfNull (self_is_null s) &&
    retained removed GuardCallableType (callable_is_type s) &&
    retained removed GuardTypeVersion (type_version_matches s) &&
    retained removed GuardRecursion (recursion_has_two_frames s) &&
    retained removed GuardStackSpace (stack_space_available s).

  Definition guard_alloc_init_consuming_without
      (removed : GuardComponent) (s : State) : bool :=
    retained removed GuardPep523 (pep523_default s) &&
    retained removed GuardSelfNull (self_is_null s) &&
    retained removed GuardCallableType (callable_is_type s) &&
    retained removed GuardTypeVersion (type_version_matches s) &&
    retained removed GuardStackSpace (stack_space_available s).

  Definition specialized_call_without
      (removed : GuardComponent) (s : State) : Outcome :=
    if guard_alloc_init_without removed s
    then complete s (init_shim_completion s)
    else Deoptimized s.

  Definition specialized_call_consuming_without
      (removed : GuardComponent) (s : State) : Outcome :=
    if guard_alloc_init_consuming_without removed s
    then complete s (init_shim_completion s)
    else Deoptimized s.

  Definition guard_counterexample (removed : GuardComponent) : State :=
    {| stack := [VClass 1; VArg 2];
       ip := 4;
       exc := None;
       pep523_default := negb (component_eqb removed GuardPep523);
       self_is_null := negb (component_eqb removed GuardSelfNull);
       callable_is_type := negb (component_eqb removed GuardCallableType);
       type_version_matches :=
         negb (component_eqb removed GuardTypeVersion);
       recursion_has_two_frames :=
         negb (component_eqb removed GuardRecursion);
       stack_space_available :=
         negb (component_eqb removed GuardStackSpace);
       generic_class_completion := Returned (VResult 10);
       init_shim_completion := Returned (VResult 20) |}.

  Definition direct_guard_necessary (removed : GuardComponent) : Prop :=
    guard_alloc_init_without removed (guard_counterexample removed) = true /\
    guard_alloc_init (guard_counterexample removed) = false /\
    ~ contextual_refinement
        (specialized_call_without removed (guard_counterexample removed))
        (generic_call (guard_counterexample removed)).

  Definition consuming_guard_necessary (removed : GuardComponent) : Prop :=
    guard_alloc_init_consuming_without removed
      (guard_counterexample removed) = true /\
    guard_alloc_init_consuming (guard_counterexample removed) = false /\
    ~ contextual_refinement
        (specialized_call_consuming_without removed
          (guard_counterexample removed))
        (generic_call (guard_counterexample removed)).

  Theorem pep523_guard_necessary : direct_guard_necessary GuardPep523.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem self_null_guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem callable_type_guard_necessary :
    direct_guard_necessary GuardCallableType.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem type_version_guard_necessary :
    direct_guard_necessary GuardTypeVersion.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem recursion_guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem stack_space_guard_necessary :
    direct_guard_necessary GuardStackSpace.
  Proof. repeat split; try reflexivity; discriminate. Qed.

  Theorem pep523_guard_necessary_consuming :
    consuming_guard_necessary GuardPep523.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem self_null_guard_necessary_consuming :
    consuming_guard_necessary GuardSelfNull.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem callable_type_guard_necessary_consuming :
    consuming_guard_necessary GuardCallableType.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem type_version_guard_necessary_consuming :
    consuming_guard_necessary GuardTypeVersion.
  Proof. repeat split; try reflexivity; discriminate. Qed.
  Theorem stack_space_guard_necessary_consuming :
    consuming_guard_necessary GuardStackSpace.
  Proof. repeat split; try reflexivity; discriminate. Qed.
End CPythonCallAllocInit.

Print Assumptions CPythonCallAllocInit.dispatch_alloc_init_matches_generic.
Print Assumptions
  CPythonCallAllocInit.dispatch_alloc_init_consuming_matches_generic.
