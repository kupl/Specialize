From Stdlib Require Import List String ZArith Bool.
From CRIS.common Require Import CRIS.
From CRIS.cpython_common Require Import CompactLongCArithmetic.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

(** A hand-written logical model of CPython 3.15.0b4's BINARY_OP_ADD_INT.

    The model intentionally excludes reference counting, allocation failure,
    free-threaded execution, tracing/profiling, Tier 2/JIT, and signals.  Its
    compact-long arithmetic is source-validated against CPython C and proved
    in [CompactLongCArithmetic].  The remaining trusted boundary is object
    decoding, allocation, and [medium_from_stwodigits] result encoding. *)
Module CPythonAddInt.
  Import CompactLongCArithmetic.

  Inductive value : Type :=
  | VExactInt (payload : Z)
  | VIntSubclass (payload : Z) (binary_override : value)
  | VFloat (payload : Z)
  | VFloatSubclass (payload : Z) (binary_override : value)
  | VString (payload : string).

  Inductive exception : Type :=
  | ETypeError
  | EStackUnderflow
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

  Definition finish (s : State) (rest : list value) (result : value) : Outcome :=
    Normal {| stack := result :: rest; ip := S (ip s); exc := None |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s; ip := ip s; exc := Some e |}.

  (** Minimal generic [NB_ADD] fragment needed by the case study.  The
      subclass cases represent user-defined [__add__]/[__radd__] execution by
      returning the value stored in [add_override].  [VFloat Z] is an abstract
      mathematical payload, not an IEEE-754 model. *)
  Definition generic_binary_add (s : State) : Outcome :=
    match stack s with
    | rhs :: lhs :: rest =>
        match lhs, rhs with
        | VIntSubclass _ result, _ => finish s rest result
        | _, VIntSubclass _ result => finish s rest result
        | VFloatSubclass _ result, _ => finish s rest result
        | _, VFloatSubclass _ result => finish s rest result
        | VExactInt a, VExactInt b => finish s rest (VExactInt (a + b))
        | VExactInt a, VFloat b => finish s rest (VFloat (a + b))
        | VFloat a, VExactInt b => finish s rest (VFloat (a + b))
        | VFloat a, VFloat b => finish s rest (VFloat (a + b))
        | VString a, VString b => finish s rest (VString (String.append a b))
        | _, _ => raise_without_pop s ETypeError
        end
    | _ => raise_without_pop s EStackUnderflow
    end.

  Definition is_exact_int (v : value) : bool :=
    match v with
    | VExactInt _ => true
    | _ => false
    end.

  (** CPython's usual 30-bit-digit build represents exactly these mathematical
      integers with at most one digit.  Porting to a 15-bit-digit build only
      requires changing [compact_limit]. *)
  Definition compact_limit : Z := 2 ^ 30.

  Definition is_compact_payload (z : Z) : bool :=
    Z.ltb (- compact_limit) z && Z.ltb z compact_limit.

  Definition is_exact_compact_int (v : value) : bool :=
    match v with
    | VExactInt z => is_compact_payload z
    | _ => false
    end.

  Lemma is_exact_compact_int_true :
    forall v,
      is_exact_compact_int v = true ->
      exists z, v = VExactInt z /\ is_compact_payload z = true.
  Proof.
    intros v Hcompact.
    destruct v as [z|z override|f|f override|str];
      simpl in Hcompact; try discriminate.
    exists z. split; first reflexivity. exact Hcompact.
  Qed.

  (** This combines CPython's TOS and NOS
      [_PyLong_CheckExactAndCompact] guards. *)
  Definition guard_add_int (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ =>
        is_exact_compact_int lhs && is_exact_compact_int rhs
    | _ => false
    end.

  Definition fast_path_precondition (s : State) : Prop :=
    exists a b rest,
      stack s = VExactInt b :: VExactInt a :: rest /\
      is_compact_payload a = true /\
      is_compact_payload b = true.

  (** The representation/allocation boundary left after validating the C
      arithmetic fragment.  Allocation failure is excluded by this profile. *)
  Definition compact_long_result (payload : Z) : value :=
    VExactInt payload.

  (** Source validation binds CPython's C helper to [eval CAdd]; the Rocq
      theorem below discharges the arithmetic part of the old monolithic
      helper contract. *)
  Definition trusted_PyCompactLong_Add (a b : Z) : value :=
    compact_long_result (eval CAdd a b).

  Theorem trusted_PyCompactLong_Add_contract :
    forall a b,
      is_compact_payload a = true ->
      is_compact_payload b = true ->
      trusted_PyCompactLong_Add a b = VExactInt (a + b).
  Proof.
    intros a b _ _. unfold trusted_PyCompactLong_Add, compact_long_result.
    rewrite add_denotes_mathematical_operation. reflexivity.
  Qed.

  (** Deoptimization only changes interpreter-internal opcode/cache state,
      which is deliberately absent from this Python-visible [State]. *)
  Definition deopt (s : State) : State := s.

  Definition specialized_add_int (s : State) : Outcome :=
    if guard_add_int s then
      match stack s with
      | VExactInt b :: VExactInt a :: rest =>
          finish s rest (trusted_PyCompactLong_Add a b)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Inductive observation : Type :=
  | ObsReturn (stack : list value) (ip : nat)
  | ObsException (exc : option exception) (stack : list value) (ip : nat)
  | ObsDeopt (stack : list value) (ip : nat) (exc : option exception).

  Definition observe (out : Outcome) : observation :=
    match out with
    | Normal s => ObsReturn (stack s) (ip s)
    | Raised s => ObsException (exc s) (stack s) (ip s)
    | Deoptimized s => ObsDeopt (stack s) (ip s) (exc s)
    end.

  Definition outcome_observes (out : Outcome) (obs : observation) : Prop :=
    observe out = obs.

  (** Direction agrees with CRIS: every implementation observation is allowed
      by the generic specification.  For this deterministic one-step model,
      equality of observations is a sufficient (and stronger) proof method. *)
  Definition contextual_refinement (implementation specification : Outcome) : Prop :=
    forall obs,
      outcome_observes implementation obs ->
      outcome_observes specification obs.

  Lemma contextual_refinement_refl :
    forall out, contextual_refinement out out.
  Proof. intros out obs Hobs; exact Hobs. Qed.

  Theorem add_int_guard_sufficient :
    forall s,
      guard_add_int s = true ->
      fast_path_precondition s.
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|rhs tail].
    { discriminate. }
    destruct tail as [|lhs rest].
    { discriminate. }
    apply andb_true_iff in Hguard as [Hlhs Hrhs].
    destruct (is_exact_compact_int_true lhs Hlhs) as (a & -> & Ha).
    destruct (is_exact_compact_int_true rhs Hrhs) as (b & -> & Hb).
    exists a, b, rest.
    split; first reflexivity.
    split; assumption.
  Qed.

  Theorem add_int_refinement :
    forall s,
      guard_add_int s = true ->
      contextual_refinement
        (specialized_add_int s)
        (generic_binary_add s).
  Proof.
    intros s Hguard.
    destruct (add_int_guard_sufficient s Hguard)
      as (a & b & rest & Hstack & Ha & Hb).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    unfold specialized_add_int in Hobs.
    rewrite Hguard in Hobs.
    rewrite Hstack in Hobs.
    unfold generic_binary_add.
    rewrite Hstack.
    exact Hobs.
  Qed.

  Theorem add_int_deopt_preservation :
    forall s,
      guard_add_int s = false ->
      contextual_refinement
        (generic_binary_add (deopt s))
        (generic_binary_add s).
  Proof.
    intros s _.
    apply contextual_refinement_refl.
  Qed.

  (** A second exact-compact-int specialization sharing the same extracted
      guard schema.  This is kept in the same value/state model so that the
      generator can scale by opcode-family semantics rather than duplicating
      the machine model. *)
  Definition generic_binary_multiply (s : State) : Outcome :=
    match stack s with
    | rhs :: lhs :: rest =>
        match lhs, rhs with
        | VIntSubclass _ result, _ => finish s rest result
        | _, VIntSubclass _ result => finish s rest result
        | VFloatSubclass _ result, _ => finish s rest result
        | _, VFloatSubclass _ result => finish s rest result
        | VExactInt a, VExactInt b => finish s rest (VExactInt (a * b))
        | VExactInt a, VFloat b => finish s rest (VFloat (a * b))
        | VFloat a, VExactInt b => finish s rest (VFloat (a * b))
        | VFloat a, VFloat b => finish s rest (VFloat (a * b))
        | _, _ => raise_without_pop s ETypeError
        end
    | _ => raise_without_pop s EStackUnderflow
    end.

  Definition guard_multiply_int : State -> bool := guard_add_int.

  Definition multiply_int_fast_path_precondition : State -> Prop :=
    fast_path_precondition.

  Definition trusted_PyCompactLong_Multiply (a b : Z) : value :=
    compact_long_result (eval CMultiply a b).

  Theorem trusted_PyCompactLong_Multiply_contract :
    forall a b,
      is_compact_payload a = true ->
      is_compact_payload b = true ->
      trusted_PyCompactLong_Multiply a b = VExactInt (a * b).
  Proof.
    intros a b _ _. unfold trusted_PyCompactLong_Multiply, compact_long_result.
    rewrite multiply_denotes_mathematical_operation. reflexivity.
  Qed.

  Definition specialized_multiply_int (s : State) : Outcome :=
    if guard_multiply_int s then
      match stack s with
      | VExactInt b :: VExactInt a :: rest =>
          finish s rest (trusted_PyCompactLong_Multiply a b)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem multiply_int_guard_sufficient :
    forall s,
      guard_multiply_int s = true ->
      multiply_int_fast_path_precondition s.
  Proof. apply add_int_guard_sufficient. Qed.

  Theorem multiply_int_refinement :
    forall s,
      guard_multiply_int s = true ->
      contextual_refinement
        (specialized_multiply_int s)
        (generic_binary_multiply s).
  Proof.
    intros s Hguard.
    destruct (multiply_int_guard_sufficient s Hguard)
      as (a & b & rest & Hstack & Ha & Hb).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    unfold specialized_multiply_int in Hobs.
    rewrite Hguard in Hobs.
    rewrite Hstack in Hobs.
    unfold generic_binary_multiply.
    rewrite Hstack.
    exact Hobs.
  Qed.

  Theorem multiply_int_deopt_preservation :
    forall s,
      guard_multiply_int s = false ->
      contextual_refinement
        (generic_binary_multiply (deopt s))
        (generic_binary_multiply s).
  Proof.
    intros s _.
    apply contextual_refinement_refl.
  Qed.

  Definition generic_binary_subtract (s : State) : Outcome :=
    match stack s with
    | rhs :: lhs :: rest =>
        match lhs, rhs with
        | VIntSubclass _ result, _ => finish s rest result
        | _, VIntSubclass _ result => finish s rest result
        | VFloatSubclass _ result, _ => finish s rest result
        | _, VFloatSubclass _ result => finish s rest result
        | VExactInt a, VExactInt b => finish s rest (VExactInt (a - b))
        | VExactInt a, VFloat b => finish s rest (VFloat (a - b))
        | VFloat a, VExactInt b => finish s rest (VFloat (a - b))
        | VFloat a, VFloat b => finish s rest (VFloat (a - b))
        | _, _ => raise_without_pop s ETypeError
        end
    | _ => raise_without_pop s EStackUnderflow
    end.

  Definition guard_subtract_int : State -> bool := guard_add_int.

  Definition subtract_int_fast_path_precondition : State -> Prop :=
    fast_path_precondition.

  Definition trusted_PyCompactLong_Subtract (a b : Z) : value :=
    compact_long_result (eval CSubtract a b).

  Theorem trusted_PyCompactLong_Subtract_contract :
    forall a b,
      is_compact_payload a = true ->
      is_compact_payload b = true ->
      trusted_PyCompactLong_Subtract a b = VExactInt (a - b).
  Proof.
    intros a b _ _. unfold trusted_PyCompactLong_Subtract, compact_long_result.
    rewrite subtract_denotes_mathematical_operation. reflexivity.
  Qed.

  Definition specialized_subtract_int (s : State) : Outcome :=
    if guard_subtract_int s then
      match stack s with
      | VExactInt b :: VExactInt a :: rest =>
          finish s rest (trusted_PyCompactLong_Subtract a b)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem subtract_int_guard_sufficient :
    forall s,
      guard_subtract_int s = true ->
      subtract_int_fast_path_precondition s.
  Proof. apply add_int_guard_sufficient. Qed.

  Theorem subtract_int_refinement :
    forall s,
      guard_subtract_int s = true ->
      contextual_refinement
        (specialized_subtract_int s)
        (generic_binary_subtract s).
  Proof.
    intros s Hguard.
    destruct (subtract_int_guard_sufficient s Hguard)
      as (a & b & rest & Hstack & Ha & Hb).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    unfold specialized_subtract_int in Hobs.
    rewrite Hguard in Hobs.
    rewrite Hstack in Hobs.
    unfold generic_binary_subtract.
    rewrite Hstack.
    exact Hobs.
  Qed.

  Theorem subtract_int_deopt_preservation :
    forall s,
      guard_subtract_int s = false ->
      contextual_refinement
        (generic_binary_subtract (deopt s))
        (generic_binary_subtract s).
  Proof.
    intros s _.
    apply contextual_refinement_refl.
  Qed.

  (** CPython 3.14's consuming [_PyLong_*] uops guard exact built-in ints but
      do not require compact representation.  This is a distinct trusted
      boundary from the compact helpers above.  Reference ownership and
      allocation failure remain outside the initial observation profile. *)
  Definition guard_exact_int_binary (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_exact_int lhs && is_exact_int rhs
    | _ => false
    end.

  Definition exact_int_fast_path_precondition (s : State) : Prop :=
    exists a b rest,
      stack s = VExactInt b :: VExactInt a :: rest.

  Theorem exact_int_guard_sufficient :
    forall s,
      guard_exact_int_binary s = true ->
      exact_int_fast_path_precondition s.
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|rhs tail]; first discriminate.
    destruct tail as [|lhs rest]; first discriminate.
    apply andb_true_iff in Hguard as [Hlhs Hrhs].
    destruct lhs as [a|a override|a|a override|text];
      simpl in Hlhs; try discriminate.
    destruct rhs as [b|b override|b|b override|text];
      simpl in Hrhs; try discriminate.
    exists a, b, rest. reflexivity.
  Qed.

  Definition int_operator : Type := Z -> Z -> Z.

  Definition trusted_exact_int_binary
      (operation : int_operator) (a b : Z) : value :=
    VExactInt (operation a b).

  Definition specialized_exact_int_binary
      (operation : int_operator) (s : State) : Outcome :=
    if guard_exact_int_binary s then
      match stack s with
      | VExactInt b :: VExactInt a :: rest =>
          finish s rest (trusted_exact_int_binary operation a b)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition generic_exact_int_agrees
      (generic : State -> Outcome) (operation : int_operator) : Prop :=
    forall s a b rest,
      stack s = VExactInt b :: VExactInt a :: rest ->
      generic s = finish s rest (VExactInt (operation a b)).

  Theorem exact_int_binary_refinement :
    forall generic operation,
      generic_exact_int_agrees generic operation ->
      forall s,
        guard_exact_int_binary s = true ->
        contextual_refinement
          (specialized_exact_int_binary operation s)
          (generic s).
  Proof.
    intros generic operation Hagree s Hguard.
    destruct (exact_int_guard_sufficient s Hguard)
      as (a & b & rest & Hstack).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    unfold specialized_exact_int_binary in Hobs.
    rewrite Hguard in Hobs.
    rewrite Hstack in Hobs.
    rewrite (Hagree s a b rest Hstack).
    exact Hobs.
  Qed.

  Theorem exact_int_binary_deopt_preservation :
    forall generic s,
      guard_exact_int_binary s = false ->
      contextual_refinement (generic (deopt s)) (generic s).
  Proof.
    intros generic s _.
    apply contextual_refinement_refl.
  Qed.

  Definition trusted_PyLong_Add : Z -> Z -> value :=
    trusted_exact_int_binary Z.add.
  Definition specialized_add_exact_int : State -> Outcome :=
    specialized_exact_int_binary Z.add.

  Lemma generic_add_exact_int_agrees :
    generic_exact_int_agrees generic_binary_add Z.add.
  Proof.
    intros s a b rest Hstack.
    unfold generic_binary_add. rewrite Hstack. reflexivity.
  Qed.

  Theorem add_exact_int_refinement :
    forall s,
      guard_exact_int_binary s = true ->
      contextual_refinement
        (specialized_add_exact_int s)
        (generic_binary_add s).
  Proof.
    apply (exact_int_binary_refinement generic_binary_add Z.add).
    exact generic_add_exact_int_agrees.
  Qed.

  Definition trusted_PyLong_Multiply : Z -> Z -> value :=
    trusted_exact_int_binary Z.mul.
  Definition specialized_multiply_exact_int : State -> Outcome :=
    specialized_exact_int_binary Z.mul.

  Lemma generic_multiply_exact_int_agrees :
    generic_exact_int_agrees generic_binary_multiply Z.mul.
  Proof.
    intros s a b rest Hstack.
    unfold generic_binary_multiply. rewrite Hstack. reflexivity.
  Qed.

  Theorem multiply_exact_int_refinement :
    forall s,
      guard_exact_int_binary s = true ->
      contextual_refinement
        (specialized_multiply_exact_int s)
        (generic_binary_multiply s).
  Proof.
    apply (exact_int_binary_refinement generic_binary_multiply Z.mul).
    exact generic_multiply_exact_int_agrees.
  Qed.

  Definition trusted_PyLong_Subtract : Z -> Z -> value :=
    trusted_exact_int_binary Z.sub.
  Definition specialized_subtract_exact_int : State -> Outcome :=
    specialized_exact_int_binary Z.sub.

  Lemma generic_subtract_exact_int_agrees :
    generic_exact_int_agrees generic_binary_subtract Z.sub.
  Proof.
    intros s a b rest Hstack.
    unfold generic_binary_subtract. rewrite Hstack. reflexivity.
  Qed.

  Theorem subtract_exact_int_refinement :
    forall s,
      guard_exact_int_binary s = true ->
      contextual_refinement
        (specialized_subtract_exact_int s)
        (generic_binary_subtract s).
  Proof.
    apply (exact_int_binary_refinement generic_binary_subtract Z.sub).
    exact generic_subtract_exact_int_agrees.
  Qed.

  (** Deliberately weakened guard: [PyLong_Check] instead of
      [PyLong_CheckExact]. *)
  Definition is_int_including_subclasses (v : value) : bool :=
    match v with
    | VExactInt z | VIntSubclass z _ => is_compact_payload z
    | _ => false
    end.

  Definition int_payload (v : value) : option Z :=
    match v with
    | VExactInt z | VIntSubclass z _ => Some z
    | _ => None
    end.

  Definition guard_add_int_weakened (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ =>
        is_int_including_subclasses lhs &&
        is_int_including_subclasses rhs
    | _ => false
    end.

  Definition specialized_add_int_weakened (s : State) : Outcome :=
    if guard_add_int_weakened s then
      match stack s with
      | rhs :: lhs :: rest =>
          match int_payload lhs, int_payload rhs with
          | Some a, Some b => finish s rest (trusted_PyCompactLong_Add a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition subclass_counterexample : State :=
    {| stack := [VExactInt 2; VIntSubclass 40 (VString "override")];
       ip := 7%nat;
       exc := None |}.

  Theorem weakened_guard_accepts_subclass :
    guard_add_int_weakened subclass_counterexample = true.
  Proof. reflexivity. Qed.

  Theorem weakened_guard_is_unsound :
    ~ contextual_refinement
        (specialized_add_int_weakened subclass_counterexample)
        (generic_binary_add subclass_counterexample).
  Proof.
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (specialized_add_int_weakened subclass_counterexample)) eq_refl).
    discriminate Href.
  Qed.

End CPythonAddInt.

Print Assumptions CPythonAddInt.add_int_guard_sufficient.
Print Assumptions CPythonAddInt.add_int_refinement.
Print Assumptions CPythonAddInt.add_int_deopt_preservation.
Print Assumptions CPythonAddInt.multiply_int_guard_sufficient.
Print Assumptions CPythonAddInt.multiply_int_refinement.
Print Assumptions CPythonAddInt.multiply_int_deopt_preservation.
Print Assumptions CPythonAddInt.subtract_int_guard_sufficient.
Print Assumptions CPythonAddInt.subtract_int_refinement.
Print Assumptions CPythonAddInt.subtract_int_deopt_preservation.
Print Assumptions CPythonAddInt.exact_int_guard_sufficient.
Print Assumptions CPythonAddInt.add_exact_int_refinement.
Print Assumptions CPythonAddInt.multiply_exact_int_refinement.
Print Assumptions CPythonAddInt.subtract_exact_int_refinement.
Print Assumptions CPythonAddInt.weakened_guard_is_unsound.
