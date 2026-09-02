From Stdlib Require Import List Bool Arith.
Import ListNotations.

(** Logical observation boundary for CPython's descriptor-driven
    [BINARY_OP_EXTEND].  The final positive theorem uses relations of
    observable completions: CompCert supplies equality of the selected fast
    and generic C execution relations, and an arbitrary observation quotient
    is lifted through that equality.  The older deterministic completion
    fields remain only for the guard-deletion counterexample below. *)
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

  (** Relation-valued execution is the positive proof interface.  It avoids
      choosing one result from a possibly nondeterministic external C call.
      A CompCert certificate may therefore establish agreement without a
      handwritten denotation for the opaque helper. *)
  Definition completion_relation : Type := completion -> Prop.
  Definition outcome_relation : Type := Outcome -> Prop.

  Definition run_relation
      (s : State) (completions : completion_relation) : outcome_relation :=
    fun outcome =>
      exists completed,
        completions completed /\ run s completed = outcome.

  Definition generic_binary_op_relation
      (s : State) (generic_completions : completion_relation)
      : outcome_relation :=
    run_relation s generic_completions.

  Definition specialized_extend_relation
      (s : State) (fast_completions : completion_relation)
      : outcome_relation :=
    if guard_extend s
    then run_relation s fast_completions
    else fun outcome => outcome = Deoptimized s.

  Definition deopt_relation (s : State) : State := s.

  Definition contextual_relational_refinement
      (implementation specification : outcome_relation) : Prop :=
    forall outcome, implementation outcome <-> specification outcome.

  Definition action_relational_contract
      (fast_completions generic_completions : completion_relation) : Prop :=
    forall completed,
      fast_completions completed <-> generic_completions completed.

  Theorem run_relation_agreement :
    forall s fast_completions generic_completions,
      action_relational_contract fast_completions generic_completions ->
      contextual_relational_refinement
        (run_relation s fast_completions)
        (run_relation s generic_completions).
  Proof.
    intros s fast_completions generic_completions Hagreement outcome.
    unfold run_relation.
    split; intros [completed [Hcompleted Houtcome]].
    - exists completed. split.
      + apply (proj1 (Hagreement completed)). exact Hcompleted.
      + exact Houtcome.
    - exists completed. split.
      + apply (proj2 (Hagreement completed)). exact Hcompleted.
      + exact Houtcome.
  Qed.

  Theorem relational_refinement :
    forall s fast_completions generic_completions,
      action_relational_contract fast_completions generic_completions ->
      guard_extend s = true ->
      contextual_relational_refinement
        (specialized_extend_relation s fast_completions)
        (generic_binary_op_relation s generic_completions).
  Proof.
    intros s fast_completions generic_completions Hagreement Hguard.
    unfold specialized_extend_relation, generic_binary_op_relation.
    rewrite Hguard.
    apply run_relation_agreement. exact Hagreement.
  Qed.

  Theorem relational_deopt_preservation :
    forall s generic_completions,
      guard_extend s = false ->
      contextual_relational_refinement
        (generic_binary_op_relation (deopt_relation s) generic_completions)
        (generic_binary_op_relation s generic_completions).
  Proof. intros s generic_completions _. intros outcome. reflexivity. Qed.

  Definition dispatch_extend_relation
      (s : State)
      (fast_completions generic_completions : completion_relation)
      : outcome_relation :=
    if guard_extend s
    then specialized_extend_relation s fast_completions
    else generic_binary_op_relation (deopt_relation s) generic_completions.

  Theorem relational_dispatch_matches_generic :
    forall s fast_completions generic_completions,
      action_relational_contract fast_completions generic_completions ->
      contextual_relational_refinement
        (dispatch_extend_relation s fast_completions generic_completions)
        (generic_binary_op_relation s generic_completions).
  Proof.
    intros s fast_completions generic_completions Hagreement.
    unfold dispatch_extend_relation.
    destruct (guard_extend s) eqn:Hguard.
    - apply relational_refinement; assumption.
    - apply relational_deopt_preservation. exact Hguard.
  Qed.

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
