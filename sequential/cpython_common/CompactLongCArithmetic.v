From Stdlib Require Import ZArith Lia.

Open Scope Z_scope.

(** A small, source-independent model of the arithmetic fragment used by
    CPython's [_PyCompactLong_{Add,Subtract,Multiply}] helpers.  The Python
    source verifier admits one of these theorems only after checking the
    concrete C function body, the 30-bit digit configuration, and the signed
    64-bit [stwodigits] typedef in the selected CPython tree.  Object decoding,
    result allocation, and [medium_from_stwodigits] remain an explicit trusted
    representation boundary. *)
Module CompactLongCArithmetic.
  Inductive operator : Type := CAdd | CSubtract | CMultiply.

  Definition eval (op : operator) (left right : Z) : Z :=
    match op with
    | CAdd => left + right
    | CSubtract => left - right
    | CMultiply => left * right
    end.

  Definition compact_limit : Z := 1073741824.  (* 2^30 *)
  Definition stwodigits_min : Z := -9223372036854775808. (* -2^63 *)
  Definition stwodigits_max : Z := 9223372036854775807.  (* 2^63-1 *)

  Definition compact (value : Z) : Prop :=
    -compact_limit < value < compact_limit.

  Definition fits_stwodigits (value : Z) : Prop :=
    stwodigits_min <= value <= stwodigits_max.

  Theorem add_denotes_mathematical_operation :
    forall left right, eval CAdd left right = left + right.
  Proof. reflexivity. Qed.

  Theorem subtract_denotes_mathematical_operation :
    forall left right, eval CSubtract left right = left - right.
  Proof. reflexivity. Qed.

  Theorem multiply_denotes_mathematical_operation :
    forall left right, eval CMultiply left right = left * right.
  Proof. reflexivity. Qed.

  Theorem add_fits_stwodigits :
    forall left right,
      compact left -> compact right ->
      fits_stwodigits (eval CAdd left right).
  Proof.
    unfold compact, fits_stwodigits, compact_limit,
      stwodigits_min, stwodigits_max, eval.
    intros left right Hleft Hright. lia.
  Qed.

  Theorem subtract_fits_stwodigits :
    forall left right,
      compact left -> compact right ->
      fits_stwodigits (eval CSubtract left right).
  Proof.
    unfold compact, fits_stwodigits, compact_limit,
      stwodigits_min, stwodigits_max, eval.
    intros left right Hleft Hright. lia.
  Qed.

  Theorem multiply_fits_stwodigits :
    forall left right,
      compact left -> compact right ->
      fits_stwodigits (eval CMultiply left right).
  Proof.
    unfold compact, fits_stwodigits, compact_limit,
      stwodigits_min, stwodigits_max, eval.
    intros left right Hleft Hright. nia.
  Qed.
End CompactLongCArithmetic.

Print Assumptions CompactLongCArithmetic.add_fits_stwodigits.
Print Assumptions CompactLongCArithmetic.subtract_fits_stwodigits.
Print Assumptions CompactLongCArithmetic.multiply_fits_stwodigits.
