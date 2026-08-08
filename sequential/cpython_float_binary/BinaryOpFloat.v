From Stdlib Require Import List ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.

(** Shared logical schema for CPython 3.15.0b4's exact-float binary
    specializations.  [VFloat Z] is the abstract float domain inherited from
    the first binary-op model: the trusted direct-uop contract hides IEEE-754
    representation details and successful [PyFloat_FromDouble] allocation.
    Allocation failure is outside this initial proof profile. *)
Module CPythonFloatBinary.
  Import CPythonAddInt.

  Definition is_exact_float (v : value) : bool :=
    match v with
    | VFloat _ => true
    | _ => false
    end.

  Lemma is_exact_float_true :
    forall v,
      is_exact_float v = true ->
      exists z, v = VFloat z.
  Proof.
    intros [z|z override|z|z override|str] Hfloat;
      simpl in Hfloat; try discriminate.
    exists z. reflexivity.
  Qed.

  Definition is_float_including_subclasses (v : value) : bool :=
    match v with
    | VFloat _ | VFloatSubclass _ _ => true
    | _ => false
    end.

  Definition float_payload (v : value) : option Z :=
    match v with
    | VFloat z | VFloatSubclass z _ => Some z
    | _ => None
    end.

  Definition guard_float_binary (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_exact_float lhs && is_exact_float rhs
    | _ => false
    end.

  Definition float_binary_fast_path_precondition (s : State) : Prop :=
    exists a b rest,
      stack s = VFloat b :: VFloat a :: rest.

  Theorem float_binary_guard_sufficient :
    forall s,
      guard_float_binary s = true ->
      float_binary_fast_path_precondition s.
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|rhs tail]; first discriminate.
    destruct tail as [|lhs rest]; first discriminate.
    apply andb_true_iff in Hguard as [Hlhs Hrhs].
    destruct (is_exact_float_true lhs Hlhs) as (a & ->).
    destruct (is_exact_float_true rhs Hrhs) as (b & ->).
    exists a, b, rest. reflexivity.
  Qed.

  Definition float_operator : Type := Z -> Z -> Z.

  (** Imaginary specification for a successful direct float uop.  Its
      operation parameter is instantiated from the extracted opcode schema. *)
  Definition trusted_float_binary (operation : float_operator) (a b : Z)
      : value :=
    VFloat (operation a b).

  Definition specialized_float_binary
      (operation : float_operator) (s : State) : Outcome :=
    if guard_float_binary s then
      match stack s with
      | VFloat b :: VFloat a :: rest =>
          finish s rest (trusted_float_binary operation a b)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition generic_float_agrees
      (generic : State -> Outcome) (operation : float_operator) : Prop :=
    forall s a b rest,
      stack s = VFloat b :: VFloat a :: rest ->
      generic s = finish s rest (VFloat (operation a b)).

  Theorem float_binary_refinement :
    forall generic operation,
      generic_float_agrees generic operation ->
      forall s,
        guard_float_binary s = true ->
        contextual_refinement
          (specialized_float_binary operation s)
          (generic s).
  Proof.
    intros generic operation Hagree s Hguard.
    destruct (float_binary_guard_sufficient s Hguard)
      as (a & b & rest & Hstack).
    unfold contextual_refinement, outcome_observes.
    intros obs Hobs.
    unfold specialized_float_binary in Hobs.
    rewrite Hguard, Hstack in Hobs.
    rewrite (Hagree s a b rest Hstack).
    exact Hobs.
  Qed.

  Theorem float_binary_deopt_preservation :
    forall generic s,
      guard_float_binary s = false ->
      contextual_refinement (generic (deopt s)) (generic s).
  Proof.
    intros generic s _.
    apply contextual_refinement_refl.
  Qed.

  Definition guard_add_float : State -> bool := guard_float_binary.
  Definition add_float_fast_path_precondition : State -> Prop :=
    float_binary_fast_path_precondition.
  Definition trusted_BinaryOpAddFloat : Z -> Z -> value :=
    trusted_float_binary Z.add.
  Definition specialized_add_float : State -> Outcome :=
    specialized_float_binary Z.add.

  Lemma generic_add_float_agrees :
    generic_float_agrees generic_binary_add Z.add.
  Proof.
    intros s a b rest Hstack.
    unfold generic_binary_add. rewrite Hstack. reflexivity.
  Qed.

  Theorem add_float_guard_sufficient :
    forall s,
      guard_add_float s = true ->
      add_float_fast_path_precondition s.
  Proof. apply float_binary_guard_sufficient. Qed.

  Theorem add_float_refinement :
    forall s,
      guard_add_float s = true ->
      contextual_refinement
        (specialized_add_float s)
        (generic_binary_add s).
  Proof.
    apply (float_binary_refinement generic_binary_add Z.add).
    exact generic_add_float_agrees.
  Qed.

  Theorem add_float_deopt_preservation :
    forall s,
      guard_add_float s = false ->
      contextual_refinement
        (generic_binary_add (deopt s))
        (generic_binary_add s).
  Proof. apply float_binary_deopt_preservation. Qed.

  Definition guard_multiply_float : State -> bool := guard_float_binary.
  Definition multiply_float_fast_path_precondition : State -> Prop :=
    float_binary_fast_path_precondition.
  Definition trusted_BinaryOpMultiplyFloat : Z -> Z -> value :=
    trusted_float_binary Z.mul.
  Definition specialized_multiply_float : State -> Outcome :=
    specialized_float_binary Z.mul.

  Lemma generic_multiply_float_agrees :
    generic_float_agrees generic_binary_multiply Z.mul.
  Proof.
    intros s a b rest Hstack.
    unfold generic_binary_multiply. rewrite Hstack. reflexivity.
  Qed.

  Theorem multiply_float_guard_sufficient :
    forall s,
      guard_multiply_float s = true ->
      multiply_float_fast_path_precondition s.
  Proof. apply float_binary_guard_sufficient. Qed.

  Theorem multiply_float_refinement :
    forall s,
      guard_multiply_float s = true ->
      contextual_refinement
        (specialized_multiply_float s)
        (generic_binary_multiply s).
  Proof.
    apply (float_binary_refinement generic_binary_multiply Z.mul).
    exact generic_multiply_float_agrees.
  Qed.

  Theorem multiply_float_deopt_preservation :
    forall s,
      guard_multiply_float s = false ->
      contextual_refinement
        (generic_binary_multiply (deopt s))
        (generic_binary_multiply s).
  Proof. apply float_binary_deopt_preservation. Qed.

  Definition guard_subtract_float : State -> bool := guard_float_binary.
  Definition subtract_float_fast_path_precondition : State -> Prop :=
    float_binary_fast_path_precondition.
  Definition trusted_BinaryOpSubtractFloat : Z -> Z -> value :=
    trusted_float_binary Z.sub.
  Definition specialized_subtract_float : State -> Outcome :=
    specialized_float_binary Z.sub.

  Lemma generic_subtract_float_agrees :
    generic_float_agrees generic_binary_subtract Z.sub.
  Proof.
    intros s a b rest Hstack.
    unfold generic_binary_subtract. rewrite Hstack. reflexivity.
  Qed.

  Theorem subtract_float_guard_sufficient :
    forall s,
      guard_subtract_float s = true ->
      subtract_float_fast_path_precondition s.
  Proof. apply float_binary_guard_sufficient. Qed.

  Theorem subtract_float_refinement :
    forall s,
      guard_subtract_float s = true ->
      contextual_refinement
        (specialized_subtract_float s)
        (generic_binary_subtract s).
  Proof.
    apply (float_binary_refinement generic_binary_subtract Z.sub).
    exact generic_subtract_float_agrees.
  Qed.

  Theorem subtract_float_deopt_preservation :
    forall s,
      guard_subtract_float s = false ->
      contextual_refinement
        (generic_binary_subtract (deopt s))
        (generic_binary_subtract s).
  Proof. apply float_binary_deopt_preservation. Qed.
End CPythonFloatBinary.

Print Assumptions CPythonFloatBinary.float_binary_refinement.
Print Assumptions CPythonFloatBinary.add_float_refinement.
Print Assumptions CPythonFloatBinary.multiply_float_refinement.
Print Assumptions CPythonFloatBinary.subtract_float_refinement.
