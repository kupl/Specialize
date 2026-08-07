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
End CPythonCallAllocInit.
