From Stdlib Require Import List Bool Arith.
Import ListNotations.

(** Logical observation boundary for CPython's descriptor-driven
    [BINARY_OP_EXTEND].  Concrete descriptor helpers remain an explicit
    imaginary-specification boundary: [action_contract] states that the
    selected descriptor action implements the generic operation at its oparg. *)
Module CPythonBinaryOpExtend.
  Inductive value := VObject (identity : nat).
  Inductive exception := EHelper (identity : nat) | EStackUnderflow.
  Inductive completion := Returned (result : value) | Raised (error : exception).

  Record State := {
    stack : list value;
    ip : nat;
    exc : option exception;
    descriptor_guard : bool;
    generic_completion : completion;
    action_completion : completion;
  }.

  Inductive Outcome := Normal (state : State) | Exception (state : State)
                     | Deoptimized (state : State).

  Definition observe (s : State) (rest : list value) (c : completion) : Outcome :=
    match c with
    | Returned result =>
        Normal {| stack := result :: rest; ip := S (ip s); exc := None;
                  descriptor_guard := descriptor_guard s;
                  generic_completion := generic_completion s;
                  action_completion := action_completion s |}
    | Raised error =>
        Exception {| stack := stack s; ip := ip s; exc := Some error;
                     descriptor_guard := descriptor_guard s;
                     generic_completion := generic_completion s;
                     action_completion := action_completion s |}
    end.

  Definition run (s : State) (c : completion) : Outcome :=
    match stack s with
    | _rhs :: _lhs :: rest => observe s rest c
    | _ => Exception {| stack := stack s; ip := ip s;
                        exc := Some EStackUnderflow;
                        descriptor_guard := descriptor_guard s;
                        generic_completion := generic_completion s;
                        action_completion := action_completion s |}
    end.

  Definition generic_binary_op (s : State) := run s (generic_completion s).
  Definition guard_extend (s : State) := descriptor_guard s.
  Definition fast_path_precondition (s : State) : Prop :=
    descriptor_guard s = true /\ exists rhs lhs rest, stack s = rhs :: lhs :: rest.
  Definition specialized_extend (s : State) : Outcome :=
    if guard_extend s then run s (action_completion s) else Deoptimized s.
  Definition deopt (s : State) := s.
  Definition contextual_refinement (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Definition action_contract (s : State) : Prop :=
    action_completion s = generic_completion s.

  Theorem guard_sufficient : forall s,
    guard_extend s = true ->
    (exists rhs lhs rest, stack s = rhs :: lhs :: rest) ->
    fast_path_precondition s.
  Proof. intros s Hg Hstack. split; assumption. Qed.

  Theorem refinement : forall s,
    action_contract s -> guard_extend s = true ->
    contextual_refinement (specialized_extend s) (generic_binary_op s).
  Proof.
    intros s Hcontract Hg. unfold contextual_refinement, specialized_extend,
      guard_extend, generic_binary_op, action_contract in *. rewrite Hg, Hcontract. reflexivity.
  Qed.

  Theorem deopt_preservation : forall s,
    guard_extend s = false ->
    contextual_refinement (generic_binary_op (deopt s)) (generic_binary_op s).
  Proof. intros; reflexivity. Qed.

  Definition dispatch_extend (s : State) : Outcome :=
    if guard_extend s
    then specialized_extend s
    else generic_binary_op (deopt s).

  Theorem dispatch_extend_matches_generic : forall s,
    action_contract s ->
    dispatch_extend s = generic_binary_op s.
  Proof.
    intros s Hcontract. unfold dispatch_extend.
    destruct (guard_extend s) eqn:Hguard.
    - apply refinement; assumption.
    - reflexivity.
  Qed.

  (** RQ2 mutation semantics for deleting [_GUARD_BINARY_OP_EXTEND]'s
      descriptor/type match.  The action contract is intentionally scoped by
      that match: outside it, the cached descriptor action may implement a
      different operation than current generic dispatch. *)
  Definition guard_extend_without_match (_s : State) : bool := true.

  Definition specialized_extend_without_match (s : State) : Outcome :=
    if guard_extend_without_match s
    then run s (action_completion s)
    else Deoptimized s.

  Definition descriptor_mismatch_state : State :=
    {| stack := [VObject 2; VObject 1];
       ip := 0;
       exc := None;
       descriptor_guard := false;
       generic_completion := Returned (VObject 30);
       action_completion := Returned (VObject 40) |}.

  Example descriptor_match_guard_is_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. repeat split; discriminate. Qed.
End CPythonBinaryOpExtend.

Print Assumptions CPythonBinaryOpExtend.descriptor_match_guard_is_necessary.
